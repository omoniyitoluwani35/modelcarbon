from odoo import http
from odoo.http import request


class HmoClaimNoteController(http.Controller):

    @http.route('/api/post_claim_note', type='jsonrpc', auth='user', methods=['POST'], csrf=False)
    def post_claim_note(self, **params):
        """Receive a chatter message from the provider portal.

        portal_ref is the portal claim number, stored here as api_ref.
        """
        ref = params.get('portal_ref')
        claim = request.env['purchase.order'].sudo().search([('api_ref', '=', ref)], limit=1) if ref else None
        if not claim:
            return {'status': 'not_found', 'message': 'No HMO claim with portal reference %s' % ref}
        request.env['hmo.chatter.sync'].sudo().receive_message(claim, params)
        return {'status': 'ok'}
