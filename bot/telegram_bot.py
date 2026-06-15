import html
import logging
import os
import re
from typing import Optional

import aiohttp
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

API_URL = os.getenv('API_URL', 'http://api:8000/api/v1').rstrip('/')
BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
SCAM_TYPES = {'investment', 'sim_swap', 'phishing', 'romance', 'prize', 'employment', 'mpesa_fraud', 'extortion', 'other'}


class KesiwaBot:
    def __init__(self):
        if not BOT_TOKEN:
            raise RuntimeError('TELEGRAM_BOT_TOKEN is not set')

        self.app = Application.builder().token(BOT_TOKEN).build()
        self.setup_handlers()

    def setup_handlers(self):
        self.app.add_handler(CommandHandler('start', self.start_command))
        self.app.add_handler(CommandHandler('help', self.help_command))
        self.app.add_handler(CommandHandler('check', self.check_command))
        self.app.add_handler(CommandHandler('report', self.report_command))
        self.app.add_handler(CommandHandler('stats', self.stats_command))
        self.app.add_handler(CommandHandler('about', self.about_command))
        self.app.add_handler(CallbackQueryHandler(self.button_callback))
        self.app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message))

    @staticmethod
    def _escape(value: str) -> str:
        return html.escape(str(value), quote=False)

    @staticmethod
    def _normalize_phone(identifier: str) -> str:
        digits = re.sub(r'\D+', '', identifier)
        if digits.startswith('254') and len(digits) == 12:
            return f'0{digits[3:]}'
        if digits.startswith('0') and len(digits) == 10:
            return digits
        return identifier

    @staticmethod
    def _determine_type(identifier: str) -> tuple[str, str]:
        normalized = identifier.strip()
        lower = normalized.lower()

        if lower.startswith('paybill'):
            return KesiwaBot._normalize_phone(normalized.replace('paybill', '', 1).strip()), 'paybill'
        if lower.startswith('till'):
            return KesiwaBot._normalize_phone(normalized.replace('till', '', 1).strip()), 'till'
        if re.fullmatch(r'0[17]\d{8}', normalized) or re.fullmatch(r'\+254[17]\d{8}', normalized):
            return KesiwaBot._normalize_phone(normalized), 'phone'
        if normalized.isdigit() and len(normalized) == 6:
            return normalized, 'paybill'
        if normalized.isdigit() and len(normalized) == 5:
            return normalized, 'till'
        if lower.startswith('http://') or lower.startswith('https://'):
            return normalized, 'url'
        return normalized, 'phone'

    async def _request_json(self, method: str, path: str, **kwargs) -> tuple[int, dict]:
        url = f'{API_URL}{path}'
        async with aiohttp.ClientSession() as session:
            async with session.request(method, url, timeout=aiohttp.ClientTimeout(total=10), **kwargs) as resp:
                try:
                    data = await resp.json()
                except Exception:
                    data = {}
                return resp.status, data

    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        keyboard = [
            [InlineKeyboardButton('Check Number', callback_data='check')],
            [InlineKeyboardButton('Report Scam', callback_data='report')],
            [InlineKeyboardButton('Statistics', callback_data='stats')],
            [InlineKeyboardButton('Safety Tips', callback_data='tips')],
        ]
        await update.message.reply_text(
            '<b>Welcome to Kesiwa - Kenya\'s Scam Shield!</b>\n\n'
            'I help protect you from mobile money and online scams.\n\n'
            '<b>Quick commands:</b>\n'
            '/check 0712345678 - Check a phone number\n'
            '/report 0722333444 investment - Report a scam\n'
            '/stats - View statistics\n'
            '/help - Show all commands\n\n'
            'Together we stop scammers.',
            parse_mode='HTML',
            reply_markup=InlineKeyboardMarkup(keyboard),
        )

    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text(
            '<b>Kesiwa Bot Help</b>\n\n'
            '<b>Commands:</b>\n'
            '/start - Restart the bot\n'
            '/help - Show this help\n'
            '/check &lt;number&gt; - Check a phone number or Paybill\n'
            '/report &lt;number&gt; &lt;type&gt; - Report a scam\n'
            '/stats - View scam statistics\n'
            '/about - About Kesiwa\n\n'
            '<b>Examples:</b>\n'
            '/check 0712345678\n'
            '/check Paybill 123456\n'
            '/report 0722333444 investment\n'
            '/report 123456 phishing Suspicious message text\n\n'
            '<b>Scam types:</b>\n'
            'investment, sim_swap, phishing, romance, prize, employment, mpesa_fraud, extortion, other\n\n'
            '<b>Safety tips:</b>\n'
            '1. Never share your M-Pesa PIN\n'
            '2. Verify urgent requests through official channels\n'
            '3. If it is too good to be true, it is a scam\n'
            '4. Always check before sending money',
            parse_mode='HTML',
        )

    async def check_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not context.args:
            await update.message.reply_text(
                'Please provide a number to check.\n\nExample: <code>/check 0712345678</code>',
                parse_mode='HTML',
            )
            return

        identifier, id_type = self._determine_type(context.args[0])
        await update.message.chat.send_action(action='typing')

        status, result = await self._request_json(
            'POST',
            '/check',
            json={'identifier': identifier, 'identifier_type': id_type},
        )

        if status == 200:
            is_scam = bool(result.get('is_scam'))
            report_count = result.get('report_count', 0)
            confidence = float(result.get('confidence') or 0)
            scam_type = result.get('scam_type') or 'Unknown'

            if is_scam:
                message = (
                    '<b>SCAM ALERT!</b>\n\n'
                    f'<b>Number:</b> <code>{self._escape(identifier)}</code>\n'
                    f'<b>Type:</b> {self._escape(scam_type)}\n'
                    f'<b>Reports:</b> {report_count}\n'
                    f'<b>Confidence:</b> {confidence * 100:.0f}%\n\n'
                    '<b>Do not send money or share personal information.</b>\n\n'
                    '<b>What to do:</b>\n'
                    '• Block this number\n'
                    '• Report to police: 999\n'
                    '• Share this warning'
                )
            else:
                message = (
                    '<b>Looks Safe</b> (for now)\n\n'
                    f'<b>Number:</b> <code>{self._escape(identifier)}</code>\n'
                    f'<b>Reports:</b> {report_count}\n\n'
                    'Scammers change numbers often. Always:\n'
                    '• Verify unexpected requests\n'
                    '• Never share your PIN\n'
                    '• Trust your instincts\n\n'
                    '<b>Stay vigilant.</b>'
                )
            await update.message.reply_text(message, parse_mode='HTML')
            return

        logger.error('Check API returned status=%s body=%s', status, result)
        await update.message.reply_text('Service error. Please try again later.')

    async def report_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        if len(context.args) < 2:
            await update.message.reply_text(
                '<b>How to report a scam:</b>\n\n'
                '<code>/report [number/paybill] [scam_type] [description]</code>\n\n'
                '<b>Examples:</b>\n'
                '<code>/report 0722333444 investment</code>\n'
                '<code>/report 123456 phishing Suspicious SMS</code>\n\n'
                '<b>Scam types:</b> investment, sim_swap, phishing, romance, prize, employment, mpesa_fraud, extortion, other',
                parse_mode='HTML',
            )
            return

        identifier, id_type = self._determine_type(context.args[0])
        scam_type = context.args[1].lower()
        if scam_type not in SCAM_TYPES:
            await update.message.reply_text(
                f'Unknown scam type: <code>{self._escape(scam_type)}</code>\n\n'
                'Use one of: investment, sim_swap, phishing, romance, prize, employment, mpesa_fraud, extortion, other',
                parse_mode='HTML',
            )
            return

        description = ' '.join(context.args[2:])

        status, result = await self._request_json(
            'POST',
            '/report',
            json={
                'identifier': identifier,
                'identifier_type': id_type,
                'scam_type': scam_type,
                'description': description,
                'reporter_id': str(update.effective_user.id),
            },
        )

        if status == 200:
            await update.message.reply_text(
                '<b>Thank you for reporting.</b>\n\n'
                f'<b>Identifier:</b> <code>{self._escape(identifier)}</code>\n'
                f'<b>Type:</b> {self._escape(scam_type)}\n\n'
                'Your report helps protect other Kenyans.',
                parse_mode='HTML',
            )
            return

        logger.error('Report API returned status=%s body=%s', status, result)
        await update.message.reply_text('Failed to submit report. Please try again.')

    async def stats_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        status, stats = await self._request_json('GET', '/stats')
        if status != 200:
            logger.error('Stats API returned status=%s body=%s', status, stats)
            await update.message.reply_text('Cannot fetch statistics. Please try again later.')
            return

        top_scams = stats.get('top_scam_types') or []
        if top_scams:
            top_lines = '\n'.join(
                f'• {self._escape(item.get("scam_type", "Unknown"))}: {item.get("count", 0)}'
                for item in top_scams
            )
        else:
            top_lines = 'No top scam type data yet.'

        await update.message.reply_text(
            '<b>Kesiwa Scam Statistics</b>\n\n'
            f'<b>Total scammers blocked:</b> {stats.get("total_scammers", 0)}\n'
            f'<b>Total user reports:</b> {stats.get("total_reports", 0)}\n\n'
            '<b>Top scam types:</b>\n'
            f'{top_lines}\n\n'
            f'<b>Last updated:</b> {self._escape(str(stats.get("last_updated", "N/A"))[:19])}\n\n'
            'Report scammers using /report to keep the community safer.',
            parse_mode='HTML',
        )

    async def about_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text(
            '<b>About Kesiwa</b>\n\n'
            'Kesiwa means shield. It is a community-powered scam prevention system for Kenya.\n\n'
            '<b>Mission:</b> Protect Kenyans from mobile money and online scams.\n\n'
            '<b>How it works:</b>\n'
            '1. Users report scam phone numbers and Paybills\n'
            '2. The system flags suspicious identifiers\n'
            '3. Others can check before sending money\n\n'
            '<b>Emergency contacts:</b> Police 999 | Safaricom 100',
            parse_mode='HTML',
        )

    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        message_text = update.message.text.strip()
        phone_pattern = r'(?:0[17]|\+254)\d{8}'
        phones = re.findall(phone_pattern, message_text)

        if phones:
            context.args = [phones[0]]
            await self.check_command(update, context)
            return

        try:
            from ml.scam_detector import detector

            result = detector.predict_from_message(message_text)
            if result.get('is_scam') and float(result.get('confidence') or 0) > 0.6:
                await update.message.reply_text(
                    '<b>Potential scam detected.</b>\n\n'
                    f'<b>Confidence:</b> {float(result.get("confidence") or 0) * 100:.0f}%\n'
                    f'<b>Type:</b> {self._escape(result.get("scam_type", "Unknown"))}\n\n'
                    'Do not reply, click links, share your PIN, or send money.\n'
                    'Report suspicious identifiers using /report.',
                    parse_mode='HTML',
                )
        except Exception as exc:
            logger.info('Message text analysis skipped: %s', exc)
            await update.message.reply_text(
                'Send me a phone number, Paybill, or a /check command to verify an identifier.\n\n'
                'Use /help to see all commands.'
            )

    async def button_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()

        if query.data == 'check':
            await query.edit_message_text(
                'Send me a phone number or Paybill to check.\n\nExample: <code>0712345678</code>',
                parse_mode='HTML',
            )
        elif query.data == 'report':
            await query.edit_message_text(
                '<b>Report format:</b>\n\n'
                '<code>/report [number/paybill] [type] [description]</code>\n\n'
                'Example: <code>/report 0722333444 investment</code>\n\n'
                'Types: investment, sim_swap, phishing, romance, prize, other',
                parse_mode='HTML',
            )
        elif query.data == 'stats':
            await self.stats_command(update, context)
        elif query.data == 'tips':
            await query.edit_message_text(
                '<b>Safety Tips to Avoid Scams</b>\n\n'
                '1. Never share your M-Pesa PIN\n'
                '2. Verify urgent requests\n'
                '3. Too good to be true? It is probably a scam\n'
                '4. Check before sending money\n'
                '5. Report suspicious activity\n\n'
                '<b>Emergency contacts:</b>\n'
                'Police: 999\n'
                'Safaricom: 100',
                parse_mode='HTML',
            )

    def run(self):
        logger.info('Kesiwa Bot starting')
        self.app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == '__main__':
    KesiwaBot().run()
