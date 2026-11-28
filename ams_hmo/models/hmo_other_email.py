from odoo import _, api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools import email_normalize


class HmoOtherEmail(models.Model):
    _name = 'hmo.other.email'
    _description = 'HMO Zone Other Email'
    _rec_name = 'email'
    _order = 'zone_id, email'

    email = fields.Char(string='Email', required=True)
    zone_id = fields.Many2one('hmo.zone', string='Zone', required=True, index=True, ondelete='cascade')
    active = fields.Boolean(default=True)

    _zone_email_uniq = models.Constraint('UNIQUE(zone_id, email)', 'This email is already on the zone.')

    @api.constrains('email')
    def _check_email(self):
        for rec in self:
            if not email_normalize(rec.email or ''):
                raise ValidationError(_("'%s' is not a valid email address.") % rec.email)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('email'):
                vals['email'] = vals['email'].strip().lower()
        return super().create(vals_list)

    def write(self, vals):
        if vals.get('email'):
            vals['email'] = vals['email'].strip().lower()
        return super().write(vals)
