"""studio_usermodel_migration 17.0.1.0.67: remove the three Studio 'manual' fields that
data/ir_model_data.xml created on Odoo's own models:

- ir.rule.x_studio_description (text)
- ir.model.access.x_studio_user_name (char)
- ir.model.access.x_studio_number_of_users (many2many res.users,
  table x_ir_model_access_res_users_rel)

They were empty and used by no view, action or code. Odoo only allows x_ names for manual
fields, so they could not take plain names; they are removed instead (the data file is gone).
Their records were noupdate, so Odoo would not delete them by itself. Unlinking the field
records drops their columns and the many2many table. Idempotent.
"""
import logging

from odoo import SUPERUSER_ID, api

_logger = logging.getLogger(__name__)

FIELDS = (
    ("ir.rule", "x_studio_description"),
    ("ir.model.access", "x_studio_user_name"),
    ("ir.model.access", "x_studio_number_of_users"),
)
XMLIDS = (
    "field_ir_rule_x_studio_description",
    "field_ir_model_access_x_studio_user_name",
    "field_ir_model_access_x_studio_number_of_users",
)


def migrate(cr, version):
    if not version:
        return
    env = api.Environment(cr, SUPERUSER_ID, {})
    env["ir.model.data"].search(
        [("module", "=", "studio_usermodel_migration"), ("name", "in", XMLIDS)]
    ).unlink()
    Fields = env["ir.model.fields"]
    for model, name in FIELDS:
        field = Fields.search([("model", "=", model), ("name", "=", name), ("state", "=", "manual")])
        if field:
            field.unlink()
            _logger.info("studio_usermodel_migration: removed manual field %s.%s", model, name)
