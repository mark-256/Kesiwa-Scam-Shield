#!/bin/bash

echo "📊 Setting up Kesiwa Monitoring Stack"

# Start monitoring services
docker-compose -f docker-compose.monitoring.yml up -d

# Wait for services
sleep 10

echo "✅ Monitoring stack started!"
echo ""
echo "Access URLs:"
echo "  - Prometheus: http://localhost:9090"
echo "  - Grafana: http://localhost:3000 (admin/kesiwa_admin)"
echo "  - Alertmanager: http://localhost:9093"
echo ""
echo "To add metrics endpoint to your API, add:"
echo ""
echo "@app.get('/metrics')"
echo "async def metrics():"
echo "    from prometheus_client import generate_latest, CONTENT_TYPE_LATEST"
echo "    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)"
