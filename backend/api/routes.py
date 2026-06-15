import json
import os
from datetime import datetime
from typing import Any, Dict, Optional

import asyncpg
import redis
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from scam_detector import detector

app = FastAPI(title="Kesiwa API", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

db_pool = None
redis_client = None


def _model_to_dict(model: BaseModel) -> Dict[str, Any]:
    if hasattr(model, "model_dump"):
        return model.model_dump()
    return model.dict()


def _normalize_identifier(identifier: str, identifier_type: str) -> str:
    if identifier_type == "phone":
        is_valid, normalized = detector.validate_phone_number(identifier)
        if not is_valid:
            raise HTTPException(status_code=400, detail="Invalid Kenyan phone number format")
        return normalized
    if identifier_type in {"paybill", "till"}:
        is_valid, normalized = detector.validate_paybill(identifier)
        if not is_valid:
            raise HTTPException(status_code=400, detail="Invalid Paybill or Till number format")
        return normalized
    return identifier.strip()


def _identifier_analysis(identifier: str, identifier_type: str) -> Dict[str, Any]:
    analysis = detector.detect_scam_from_identifier(identifier, identifier_type)
    risk_level = detector.calculate_risk_level(
        float(analysis.get("confidence") or 0),
        0,
    )
    analysis["risk_level"] = risk_level
    return analysis


@app.on_event("startup")
async def startup_event():
    global db_pool, redis_client

    database_url = os.getenv("DATABASE_URL", "postgresql://kesiwa:secure_password@postgres:5432/kesiwa")
    db_pool = await asyncpg.create_pool(database_url, min_size=5, max_size=20)

    redis_url = os.getenv("REDIS_URL")
    if redis_url:
        redis_client = redis.Redis.from_url(redis_url, decode_responses=True)
    else:
        redis_host = os.getenv("REDIS_HOST", "redis")
        redis_port = int(os.getenv("REDIS_PORT", 6379))
        redis_client = redis.Redis(host=redis_host, port=redis_port, decode_responses=True)
    redis_client.ping()

    async with db_pool.acquire() as conn:
        await conn.execute(
            """
            CREATE TABLE IF NOT EXISTS scammers (
                id SERIAL PRIMARY KEY,
                identifier VARCHAR(100) NOT NULL,
                identifier_type VARCHAR(20) NOT NULL,
                scam_type VARCHAR(50),
                confidence_score FLOAT DEFAULT 0.0,
                report_count INT DEFAULT 1,
                risk_level VARCHAR(20),
                first_reported TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_reported TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                status VARCHAR(20) DEFAULT 'active',
                notes TEXT,
                UNIQUE(identifier, identifier_type)
            )
            """
        )
        await conn.execute("ALTER TABLE scammers ADD COLUMN IF NOT EXISTS risk_level VARCHAR(20)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_scammers_identifier ON scammers(identifier)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_scammers_identifier_type ON scammers(identifier, identifier_type)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_scammers_status ON scammers(status)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_scammers_risk ON scammers(risk_level)")

        await conn.execute(
            """
            CREATE TABLE IF NOT EXISTS reports (
                id SERIAL PRIMARY KEY,
                reporter_id VARCHAR(100),
                identifier VARCHAR(100) NOT NULL,
                identifier_type VARCHAR(20) NOT NULL,
                scam_type VARCHAR(50),
                description TEXT,
                evidence_message TEXT,
                evidence_url TEXT,
                risk_level VARCHAR(20),
                confidence_score FLOAT DEFAULT 0.0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        await conn.execute("ALTER TABLE reports ADD COLUMN IF NOT EXISTS scam_type VARCHAR(50)")
        await conn.execute("ALTER TABLE reports ADD COLUMN IF NOT EXISTS evidence_message TEXT")
        await conn.execute("ALTER TABLE reports ADD COLUMN IF NOT EXISTS risk_level VARCHAR(20)")
        await conn.execute("ALTER TABLE reports ADD COLUMN IF NOT EXISTS confidence_score FLOAT DEFAULT 0.0")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_reports_identifier ON reports(identifier)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_reports_created_at ON reports(created_at DESC)")

        await conn.execute(
            """
            INSERT INTO scammers (identifier, identifier_type, scam_type, confidence_score, report_count, risk_level)
            VALUES ('0799888777', 'phone', 'investment', 0.85, 5, 'HIGH')
            ON CONFLICT (identifier, identifier_type) DO NOTHING
            """
        )


@app.on_event("shutdown")
async def shutdown_event():
    if db_pool:
        await db_pool.close()
    if redis_client:
        redis_client.close()


@app.get("/")
async def root():
    return {"message": "Kesiwa API is running", "version": "2.0.0"}


@app.get("/health")
async def health_check():
    db_status = "connected" if db_pool else "disconnected"
    redis_status = "connected" if redis_client else "disconnected"
    if redis_client:
        try:
            redis_client.ping()
        except Exception:
            redis_status = "disconnected"
    return {
        "status": "healthy" if db_status == "connected" and redis_status == "connected" else "unhealthy",
        "timestamp": datetime.now().isoformat(),
        "database": db_status,
        "redis": redis_status,
    }


class CheckRequest(BaseModel):
    identifier: str
    identifier_type: str
    message_text: Optional[str] = None


class CheckResponse(BaseModel):
    is_scam: bool
    confidence: float
    scam_type: Optional[str]
    message: str
    report_count: int
    risk_level: Optional[str] = None
    indicators: Optional[list[str]] = None
    safety_tips: Optional[list[str]] = None


@app.post("/api/v1/check", response_model=CheckResponse)
async def check_identifier(request: CheckRequest):
    if not db_pool:
        raise HTTPException(status_code=503, detail="Database not ready")

    try:
        identifier = _normalize_identifier(request.identifier, request.identifier_type)
    except HTTPException:
        raise

    cache_key = f"{request.identifier_type}:{identifier}"
    if not request.message_text:
        try:
            cached = redis_client.get(cache_key)
            if cached:
                return CheckResponse(**json.loads(cached))
        except Exception:
            pass

    async with db_pool.acquire() as conn:
        result = await conn.fetchrow(
            """
            SELECT scam_type, confidence_score, report_count, risk_level
            FROM scammers
            WHERE identifier = $1 AND identifier_type = $2 AND status = 'active'
            """,
            identifier,
            request.identifier_type,
        )

    message_analysis = None
    if request.message_text:
        message_analysis = detector.detect_scam_from_message(request.message_text)

    identifier_analysis = _identifier_analysis(identifier, request.identifier_type)

    if result:
        response = CheckResponse(
            is_scam=True,
            confidence=float(result["confidence_score"] or 0),
            scam_type=result["scam_type"],
            message=f"SCAM ALERT: This {request.identifier_type} has been reported {result['report_count']} times.",
            report_count=int(result["report_count"] or 0),
            risk_level=result["risk_level"] or detector.calculate_risk_level(
                float(result["confidence_score"] or 0),
                int(result["report_count"] or 0),
            ),
            safety_tips=detector.get_safety_tips(result["scam_type"] or "investment"),
        )
    elif message_analysis and message_analysis["is_scam"]:
        response = CheckResponse(
            is_scam=True,
            confidence=float(message_analysis["confidence"]),
            scam_type=message_analysis["scam_type"],
            message="This message contains scam indicators.",
            report_count=0,
            risk_level=message_analysis.get("risk_score") and detector.calculate_risk_level(
                float(message_analysis["confidence"]),
                0,
            ),
            indicators=message_analysis.get("indicators") or [],
            safety_tips=detector.get_safety_tips(message_analysis["scam_type"]),
        )
    elif identifier_analysis.get("is_scam"):
        response = CheckResponse(
            is_scam=True,
            confidence=float(identifier_analysis.get("confidence") or 0),
            scam_type=identifier_analysis.get("scam_type"),
            message="This identifier contains suspicious patterns.",
            report_count=0,
            risk_level=identifier_analysis.get("risk_level"),
            indicators=identifier_analysis.get("indicators") or [],
            safety_tips=detector.get_safety_tips(identifier_analysis.get("scam_type")),
        )
    else:
        response = CheckResponse(
            is_scam=False,
            confidence=0.0,
            scam_type=None,
            message="This identifier appears safe. Always stay vigilant.",
            report_count=0,
            risk_level="UNKNOWN",
        )

    if not request.message_text:
        try:
            redis_client.setex(cache_key, 300, json.dumps(_model_to_dict(response)))
        except Exception:
            pass

    return response


class ReportRequest(BaseModel):
    identifier: str
    identifier_type: str
    scam_type: str
    description: Optional[str] = None
    reporter_id: Optional[str] = None
    evidence_message: Optional[str] = None


@app.post("/api/v1/report")
async def report_scam(request: ReportRequest):
    if not db_pool:
        raise HTTPException(status_code=503, detail="Database not ready")

    try:
        identifier = _normalize_identifier(request.identifier, request.identifier_type)
    except HTTPException:
        raise

    risk_level = "LOW"
    confidence = 0.6
    message_analysis = None
    if request.evidence_message:
        message_analysis = detector.detect_scam_from_message(request.evidence_message)
        if message_analysis["is_scam"]:
            confidence = float(message_analysis["confidence"])
            risk_level = detector.calculate_risk_level(confidence, 0)

    async with db_pool.acquire() as conn:
        existing = await conn.fetchrow(
            "SELECT id, report_count, confidence_score FROM scammers WHERE identifier = $1 AND identifier_type = $2",
            identifier,
            request.identifier_type,
        )

        if existing:
            new_count = int(existing["report_count"] or 0) + 1
            new_confidence = min(max(float(existing["confidence_score"] or 0) + 0.05, confidence), 1.0)
            await conn.execute(
                """
                UPDATE scammers
                SET report_count = $1,
                    confidence_score = $2,
                    risk_level = $3,
                    last_reported = NOW()
                WHERE id = $4
                """,
                new_count,
                new_confidence,
                detector.calculate_risk_level(new_confidence, new_count),
                existing["id"],
            )
        else:
            await conn.execute(
                """
                INSERT INTO scammers (
                    identifier,
                    identifier_type,
                    scam_type,
                    confidence_score,
                    report_count,
                    risk_level,
                    notes
                ) VALUES ($1, $2, $3, $4, 1, $5, $6)
                """,
                identifier,
                request.identifier_type,
                request.scam_type,
                confidence,
                risk_level,
                request.description,
            )

        await conn.execute(
            """
            INSERT INTO reports (
                reporter_id,
                identifier,
                identifier_type,
                scam_type,
                description,
                evidence_message,
                risk_level,
                confidence_score
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
            """,
            request.reporter_id,
            identifier,
            request.identifier_type,
            request.scam_type,
            request.description,
            request.evidence_message,
            risk_level,
            confidence,
        )

    try:
        redis_client.delete(f"{request.identifier_type}:{identifier}")
    except Exception:
        pass

    return {"status": "success", "message": "Report submitted successfully"}


@app.get("/api/v1/stats")
async def get_stats():
    if not db_pool:
        return {
            "total_scammers": 0,
            "total_reports": 0,
            "top_scam_types": [],
            "by_type": [],
            "by_risk": [],
            "last_updated": datetime.now().isoformat(),
        }

    async with db_pool.acquire() as conn:
        total_scammers = await conn.fetchval("SELECT COUNT(*) FROM scammers WHERE status = 'active'")
        total_reports = await conn.fetchval("SELECT COUNT(*) FROM reports")
        by_type = await conn.fetch(
            "SELECT scam_type, COUNT(*) AS count FROM scammers WHERE status = 'active' GROUP BY scam_type ORDER BY count DESC"
        )
        by_risk = await conn.fetch(
            "SELECT risk_level, COUNT(*) AS count FROM scammers WHERE status = 'active' GROUP BY risk_level ORDER BY count DESC"
        )

    return {
        "total_scammers": total_scammers or 0,
        "total_reports": total_reports or 0,
        "top_scam_types": [
            {"scam_type": row["scam_type"], "count": row["count"]}
            for row in by_type
        ],
        "by_type": [
            {"type": row["scam_type"], "count": row["count"]}
            for row in by_type
        ],
        "by_risk": [
            {"level": row["risk_level"], "count": row["count"]}
            for row in by_risk
        ],
        "last_updated": datetime.now().isoformat(),
    }


@app.get("/api/v1/reports/recent")
async def get_recent_reports(limit: int = 50):
    if not db_pool:
        return []

    limit = min(max(limit, 1), 200)
    async with db_pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT
                r.identifier,
                r.identifier_type,
                r.scam_type,
                r.description,
                r.evidence_message,
                r.risk_level,
                r.confidence_score,
                r.created_at,
                s.report_count
            FROM reports r
            LEFT JOIN scammers s
                ON r.identifier = s.identifier AND r.identifier_type = s.identifier_type
            ORDER BY r.created_at DESC
            LIMIT $1
            """,
            limit,
        )

    return [
        {
            "identifier": row["identifier"],
            "identifier_type": row["identifier_type"],
            "scam_type": row["scam_type"],
            "description": row["description"],
            "evidence_message": row["evidence_message"],
            "risk_level": row["risk_level"],
            "confidence_score": row["confidence_score"],
            "created_at": row["created_at"].isoformat(),
            "report_count": row["report_count"] or 0,
        }
        for row in rows
    ]


@app.post("/api/v1/analyze-message")
async def analyze_message(message: Dict[str, Any]):
    analysis = detector.detect_scam_from_message(message.get("text", ""))
    analysis["risk_level"] = detector.calculate_risk_level(
        float(analysis.get("confidence") or 0),
        0,
    )
    analysis["safety_tips"] = detector.get_safety_tips(analysis.get("scam_type"))
    return analysis


@app.post("/api/v1/mpesa/check")
async def check_mpesa_transaction(data: Dict[str, Any]):
    phone_number = data.get("phone_number")
    amount = data.get("amount", 0)

    if not phone_number:
        raise HTTPException(status_code=400, detail="phone_number is required")

    try:
        from mpesa.integration import MpesaIntegration

        mpesa = MpesaIntegration()
        if mpesa.consumer_key and mpesa.consumer_secret:
            api_base = os.getenv("KESIWA_API_BASE", "http://api:8000/api/v1")
            result = mpesa.check_transaction(phone_number, amount, api_base)
        else:
            result = mpesa.simulate_transaction_check(phone_number, amount)
        return result
    except ImportError:
        return {
            "allowed": True,
            "risk": "UNKNOWN",
            "reason": "M-Pesa integration not configured",
            "recommendation": "Verify recipient manually",
        }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
