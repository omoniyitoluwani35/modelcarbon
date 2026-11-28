"""Install hooks for ams_hmo.

ams_hmo replaces four separate modules. On install it takes over their
records (zones, account managers, mail templates, views, fields) so no data is
lost, and marks the old modules as uninstalled without running their
uninstall (which would drop the zone tables).
"""
import logging

_logger = logging.getLogger(__name__)

OLD_MODULES = ('hmo_zone', 'hmo_utilization', 'hmo_claim_comm', 'hmo_enrollee_scheme')
NEW_MODULE = 'ams_hmo'


def pre_init_hook(env):
    cr = env.cr
    cr.execute("SELECT name FROM ir_module_module WHERE name IN %s AND state IN ('installed', 'to upgrade')",
               (OLD_MODULES,))
    old = [row[0] for row in cr.fetchall()]
    if not old:
        return
    _logger.info("ams_hmo: taking over %s", ", ".join(old))
    old = tuple(old)
    cr.execute("SELECT id FROM ir_module_module WHERE name = %s", (NEW_MODULE,))
    new_id = cr.fetchone()[0]

    # Views are rebuilt from this module's XML, so drop the old ones first:
    # an old view that still mentions a removed field would block the install.
    for inherited in (True, False):
        cr.execute("""
            DELETE FROM ir_ui_view v USING ir_model_data d
             WHERE d.model = 'ir.ui.view' AND d.res_id = v.id AND d.module IN %s
               AND (v.inherit_id IS NOT NULL) = %s
        """, (old, inherited))
    cr.execute("DELETE FROM ir_model_data WHERE model = 'ir.ui.view' AND module IN %s", (old,))

    # External ids: if two old modules used the same name, keep one.
    cr.execute("""
        DELETE FROM ir_model_data d
         USING ir_model_data keep
         WHERE d.module IN %(old)s AND keep.module IN %(old)s
           AND d.name = keep.name AND d.id > keep.id
    """, {'old': old})
    cr.execute("DELETE FROM ir_model_data WHERE module = %s AND name IN "
               "(SELECT name FROM ir_model_data WHERE module IN %s)", (NEW_MODULE, old))
    cr.execute("UPDATE ir_model_data SET module = %s WHERE module IN %s", (NEW_MODULE, old))

    # SQL constraints and many2many tables are owned by module id.
    cr.execute("""
        UPDATE ir_model_constraint SET module = %s
         WHERE module IN (SELECT id FROM ir_module_module WHERE name IN %s)
    """, (new_id, old))
    cr.execute("""
        UPDATE ir_model_relation SET module = %s
         WHERE module IN (SELECT id FROM ir_module_module WHERE name IN %s)
    """, (new_id, old))

    cr.execute("UPDATE ir_module_module SET state = 'uninstalled', latest_version = NULL WHERE name IN %s",
               (old,))


def post_init_hook(env):
    migrate_zone_emails(env)


def _table_exists(cr, table):
    cr.execute("SELECT 1 FROM information_schema.tables WHERE table_name = %s", (table,))
    return bool(cr.fetchone())


def migrate_zone_emails(env):
    """Copy older zone recipients into hmo.other.email (one row per zone + email):

    - account managers selected on zones (old hmo.account.manager list)
    - the very first single 'Account Manager Email' field, for zones that
      still have no other email.
    Safe to run more than once.
    """
    cr = env.cr
    insert = """
        INSERT INTO hmo_other_email (zone_id, email, active, create_uid, write_uid, create_date, write_date)
        SELECT src.zone_id, src.email, src.active, 1, 1, now() AT TIME ZONE 'UTC', now() AT TIME ZONE 'UTC'
          FROM ({}) src
         WHERE coalesce(src.email, '') <> ''
        ON CONFLICT (zone_id, email) DO NOTHING
    """
    if _table_exists(cr, 'hmo_zone_account_manager_rel') and _table_exists(cr, 'hmo_account_manager'):
        cr.execute(insert.format("""
            SELECT DISTINCT r.zone_id, lower(trim(m.email)) AS email, coalesce(m.active, true) AS active
              FROM hmo_zone_account_manager_rel r
              JOIN hmo_account_manager m ON m.id = r.account_manager_id
        """))
        _logger.info("ams_hmo: %s account manager email(s) moved to zone other emails", cr.rowcount)
    cr.execute("""
        SELECT 1 FROM information_schema.columns
         WHERE table_name = 'hmo_zone' AND column_name = 'account_manager_email'
    """)
    if cr.fetchone():
        cr.execute(insert.format("""
            SELECT z.id AS zone_id, lower(trim(z.account_manager_email)) AS email, true AS active
              FROM hmo_zone z
             WHERE NOT EXISTS (SELECT 1 FROM hmo_other_email o WHERE o.zone_id = z.id)
        """))
