"""studio_usermodel_migration 17.0.1.0.71: repair locations per company.

res.users source_location / virtual_location are company dependent now: one field each,
with a value per company, read for the selected company (empty where none is set).
Before, there were two plain pairs: source_location / virtual_location for Jinasena
(Pvt) Ltd. and source_location_1 / virtual_location_1 for JAM (the user form showed the
_1 pair for company 2). Their values move to the company values:
- plain pair -> Jinasena (Pvt) Ltd.
- _1 pair    -> JAM (company 2)
A company that already has a value keeps it; other companies stay empty. The old columns
are left in the table (Odoo does not drop them) and are no longer read.
"""

import logging

from odoo import SUPERUSER_ID, api

_logger = logging.getLogger(__name__)

PAIRS = (
    ("source_location", "source_location", "source_location_1"),
    ("virtual_location", "virtual_location", "virtual_location_1"),
)


def _columns(cr):
    cr.execute(
        "SELECT column_name FROM information_schema.columns WHERE table_name = 'res_users'"
    )
    return {r[0] for r in cr.fetchall()}


def migrate(cr, version):
    if not version:
        return
    env = api.Environment(cr, SUPERUSER_ID, {"active_test": False})
    Company = env["res.company"]
    pvt_ltd = (
        env.ref("seed_master_data_and_settings.company_jinasena_pvt_ltd", raise_if_not_found=False)
        or Company.browse(1).exists()
    )
    jam = Company.browse(2).exists()
    cols = _columns(cr)
    Location = env["stock.location"]
    moved = 0
    for field, plain_col, second_col in PAIRS:
        for col, company in ((plain_col, pvt_ltd), (second_col, jam)):
            if not company or col not in cols:
                continue
            cr.execute(f'SELECT id, "{col}" FROM res_users WHERE "{col}" IS NOT NULL')  # noqa: S608
            for user_id, location_id in cr.fetchall():
                location = Location.browse(location_id).exists()
                if not location:
                    continue
                user = env["res.users"].browse(user_id).with_company(company)
                if user[field]:
                    continue  # the company already has its own value
                user.write({field: location.id})
                moved += 1
    _logger.info(
        "repair locations per company: %s values moved (plain -> %s, _1 -> %s)",
        moved,
        pvt_ltd.name if pvt_ltd else "-",
        jam.name if jam else "-",
    )
