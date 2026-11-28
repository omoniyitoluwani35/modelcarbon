"""hmo.account.manager became hmo.other.email (one email per zone)."""
from odoo import SUPERUSER_ID, api

from odoo.addons.ams_hmo.hooks import migrate_zone_emails


def migrate(cr, version):
    migrate_zone_emails(api.Environment(cr, SUPERUSER_ID, {}))
