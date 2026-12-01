from django.db import migrations

# Append-only audit log (§4.1): the database refuses DELETE and any UPDATE, except clearing
# user_id when an account is deleted (FK on_delete=SET_NULL).
SQL = """
CREATE FUNCTION core_auditlog_append_only() RETURNS trigger AS $$
BEGIN
  IF TG_OP = 'UPDATE' AND NEW.user_id IS NULL
     AND (to_jsonb(NEW) - 'user_id') = (to_jsonb(OLD) - 'user_id') THEN
    RETURN NEW;
  END IF;
  RAISE EXCEPTION 'audit log is append-only';
END $$ LANGUAGE plpgsql;
CREATE TRIGGER core_auditlog_append_only BEFORE UPDATE OR DELETE ON core_auditlog
  FOR EACH ROW EXECUTE FUNCTION core_auditlog_append_only();
"""
REVERSE = """
DROP TRIGGER core_auditlog_append_only ON core_auditlog;
DROP FUNCTION core_auditlog_append_only();
"""


class Migration(migrations.Migration):
    dependencies = [("core", "0002_sitesettings")]
    operations = [migrations.RunSQL(SQL, REVERSE)]
