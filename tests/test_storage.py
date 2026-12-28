from unittest import TestCase
from unittest.mock import Mock, patch
from azure.core.exceptions import HttpResponseError
from azure.core import MatchConditions
from storage import FieldStore


class Cloud(TestCase):
    def setUp(self):
        self.store=FieldStore.__new__(FieldStore)
        self.store.table=Mock()
        self.store.blob=Mock()

    def test_binding(self):
        with patch.dict("os.environ",STRATA_STORE="test",STRATA_WRITER="fake"),patch("storage.FieldStore"):
            import function_app
            names={x.get_function_name() for x in function_app.app.get_functions()}
            self.assertEqual(names,{"notebook","survey_tick"})

    def test_match(self):
        self.store.table.create_entity.return_value={"etag":"a"}
        self.store.table.update_entity.return_value={"etag":"b"}
        key="abc123"
        self.assertEqual(self.store.replace(key,None,{"Phase":"busy"}),"a")
        self.assertEqual(self.store.replace(key,"a",{"Phase":"ready"}),"b")
        call=self.store.table.update_entity.call_args
        self.assertEqual(call.kwargs["match_condition"],MatchConditions.IfNotModified)
        self.assertEqual(call.args[0]["PartitionKey"],"r1-23")
        self.assertEqual(call.args[0]["RowKey"],key)

    def test_permission(self):
        err=HttpResponseError("test")
        err.status_code=412
        self.store.blob.upload_blob.side_effect=err
        self.assertIsNone(self.store.replace("survey","a",b"x"))
        err.status_code=403
        with self.assertRaises(HttpResponseError):
            self.store.replace("survey","a",b"x")
