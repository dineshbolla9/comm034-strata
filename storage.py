"""The same version contract covers a table ticket and a survey blob."""
from azure.data.tables import TableClient, UpdateMode
from azure.storage.blob import BlobClient
from azure.identity import ManagedIdentityCredential
from azure.core import MatchConditions
from azure.core.exceptions import HttpResponseError, ResourceNotFoundError


class FieldStore:
    def __init__(self, account, client_id):
        credential = ManagedIdentityCredential(client_id=client_id)
        self.table = TableClient(f"https://{account}.table.core.windows.net",
                                 "Readings", credential=credential)
        self.blob = BlobClient(f"https://{account}.blob.core.windows.net",
                               "snapshots","field-v1.duckdb.z",credential=credential)

    @staticmethod
    def bucket(key):
        return "r1-" + key[-2:]

    def load(self,key):
        try:
            if key == "survey":
                response = self.blob.download_blob()
                return response.properties.etag, response.readall()
            row = self.table.get_entity(self.bucket(key), key)
            return row.metadata["etag"], row
        except ResourceNotFoundError:
            return None, None

    def replace(self,key,rev,entry):
        options = {"etag":rev, "match_condition":MatchConditions.IfNotModified} if rev else {}
        try:
            if key == "survey":
                op = self.blob.upload_blob(entry,overwrite=bool(rev),**options)
            else:
                entity = {"PartitionKey":self.bucket(key), "RowKey":key, **entry}
                if rev:
                    op = self.table.update_entity(entity,mode=UpdateMode.REPLACE,**options)
                else:
                    op = self.table.create_entity(entity)
            return op["etag"]
        except HttpResponseError as exc:
            if exc.status_code not in (409,412):
                raise
            return None

    def completed(self):
        condition = "PartitionKey ge 'r1-' and PartitionKey lt 'r2-' and Phase eq 'ready'"
        return [(r["RowKey"],r) for r in self.table.query_entities(condition)]
