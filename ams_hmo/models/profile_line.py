from odoo import _, fields, models
from odoo.exceptions import UserError


class ProfileLine(models.Model):
    _inherit = 'profile.line'

    is_nhis = fields.Boolean(related='partner_id.nhis', string='Is NHIS')
    other_profile_id = fields.Many2one(related='partner_id.other_profile_id', string='Other Profile')


class ProviderProfile(models.Model):
    _inherit = 'provider.profile'

    def _profile_line_payload(self, line):
        """One provider for the portal's /api/post_company(ies).

        Booleans go across as 1/0: the poster and the portal rebuild the payload
        with eval / quote-swapping + json.loads, which cannot carry true/false.
        """
        partner = line.partner_id
        return {
            'name': partner.name.replace("'", "").replace('"', ''),
            'id': partner.id,
            'username': line.name,
            'last_updated': self.json_serial(partner.write_date),
            'is_nhis': 1 if partner.nhis else 0,
            'is_private': 0 if partner.nhis else 1,
            'other_profile_id': partner.other_profile_id.id or 0,
        }

    def action_upload(self):
        # Same flow as hmo_integration's action_upload, with is_nhis,
        # is_private and other_profile_id added to every line.
        for rec in self:
            if not rec.line_ids:
                continue
            line_count = min(len(rec.line_ids), 2)
            lines = []
            cnt = total = cumm = 0
            for line in rec.line_ids:
                lines.append(rec._profile_line_payload(line))
                total += 1
                cnt += 1
                if cnt == 50:
                    response = self.env['api.poster'].post_json('api/post_companies', lines, cnt)
                    if "success" in str(response):
                        cumm = total
                        cnt = 0
                        lines = []
                    else:
                        raise UserError(_('%s Records were uploaded before an error occurred: %s') % (cumm, response))
            if total > cumm:
                url = 'api/post_companies' if line_count == 2 else 'api/post_company'
                response = self.env['api.poster'].post_json(url, lines, line_count)
                if "success" in str(response) or line_count == 1:
                    cumm = total
                else:
                    raise UserError(_('%s Records were uploaded before an error occurred: %s') % (cumm, response))
            if cumm == total:
                rec.state = 'post'
