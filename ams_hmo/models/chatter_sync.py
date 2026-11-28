"""Shared helpers for copying claim chatter between the HMO and the provider portal.

The same file (with a different poster import) lives in ams_provider on the
portal side, so both directions behave the same way.
"""
import base64
import json
import logging
import urllib.request

from markupsafe import Markup

from odoo import _, api, models
from odoo.exceptions import UserError

# Connection settings already used by hmo_integration to reach the portal.
from odoo.addons.hmo_integration.models import poster as remote_poster

_logger = logging.getLogger(__name__)

SYNC_SKIP = 'hmo_chatter_sync_skip'          # context key: do not push this message
MAX_ATTACHMENT_BYTES = 15 * 1024 * 1024       # total per message
NOTE_ROUTE = 'api/post_claim_note'
THIS_SIDE = 'HMO'


class HmoChatterSync(models.AbstractModel):
    _name = 'hmo.chatter.sync'
    _description = 'Claim chatter sync helpers'

    # ---------------------------------------------------------------- sending
    @api.model
    def _send(self, route, params):
        """POST params to the other server as JSON-RPC and return its result."""
        server = 'http://%s:%s/' % (remote_poster.HOST, remote_poster.PORT)
        session_id = self.env['api.poster'].auth_login(server)
        payload = json.dumps({'jsonrpc': '2.0', 'method': 'call', 'params': params}).encode()
        req = urllib.request.Request(
            server + route, data=payload,
            headers={'Content-Type': 'application/json', 'Cookie': 'session_id=' + session_id})
        with urllib.request.urlopen(req, timeout=60) as resp:
            reply = json.loads(resp.read().decode('utf-8'))
        if reply.get('error'):
            err = reply['error']
            raise UserError((err.get('data') or {}).get('message') or err.get('message') or str(err))
        return reply.get('result')

    @api.model
    def _message_payload(self, message, ref):
        attachments, total, skipped = [], 0, []
        for att in message.attachment_ids:
            size = att.file_size or 0
            if total + size > MAX_ATTACHMENT_BYTES:
                skipped.append(att.name)
                continue
            total += size
            datas = att.datas or b''
            attachments.append({
                'name': att.name,
                'datas': datas.decode('ascii') if isinstance(datas, bytes) else datas,
            })
        body = str(message.body or '')
        if skipped:
            body += str(Markup('<p><em>%s</em></p>') % _(
                "Attachment(s) too large to copy: %s", ", ".join(skipped)))
        return {
            'portal_ref': ref,
            'origin': THIS_SIDE,
            'author': message.author_id.name or message.email_from or '',
            'is_note': message.subtype_id.internal if message.subtype_id else True,
            'body': body,
            'attachments': attachments,
        }

    @api.model
    def push_message(self, record, message, ref):
        """Copy one chatter message to the matching claim on the other side.

        Never raises: if the other side cannot be reached, a warning is
        logged in the chatter instead so the user knows it did not go across.
        """
        try:
            result = self._send(NOTE_ROUTE, self._message_payload(message, ref)) or {}
            if result.get('status') != 'ok':
                raise UserError(result.get('message') or _('Claim %s was not found on the other side.') % ref)
        except Exception as e:  # noqa: BLE001
            _logger.warning("Chatter sync failed for %s: %s", record.display_name, e)
            record.with_context(**{SYNC_SKIP: True}).sudo().message_post(
                body=_("⚠ This message was not copied to the provider portal: %s", e),
                subtype_xmlid='mail.mt_note')

    # -------------------------------------------------------------- receiving
    @api.model
    def receive_message(self, record, params):
        origin = params.get('origin') or ''
        header = Markup('<p><strong>%s</strong></p>') % _(
            "From %(origin)s: %(author)s", origin=origin, author=params.get('author') or '')
        attachments = []
        for att in params.get('attachments') or []:
            try:
                attachments.append((att['name'], base64.b64decode(att['datas'])))
            except Exception:  # noqa: BLE001
                _logger.warning("Skipped an unreadable attachment on %s", record.display_name)
        # Received messages are posted as notes so followers on this side are
        # not emailed a second time; they never sync back (SYNC_SKIP).
        record.with_context(**{SYNC_SKIP: True}).sudo().message_post(
            body=header + Markup(params.get('body') or ''),
            message_type='comment',
            subtype_xmlid='mail.mt_note',
            attachments=attachments,
        )
