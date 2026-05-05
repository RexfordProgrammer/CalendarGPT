''' Refactored DB_Tools to use pydantic'''
import boto3
from .file_ocr import ocr

dynamodb = boto3.resource("dynamodb")
file_table = dynamodb.Table("files")

def save_file(connection_id: str, file_bytes, file_name):
    """"""
    #TODO: Add a place for this shit to go in s3
    # file_bytes
    append_file(connection_id,  ocr(file_bytes), file_name)
    
def append_file(connection_id: str,  text_content, file_name) -> None:
    """
    """
    # try:
    file_table.update_item(
        Key={"connectionId": connection_id},
        UpdateExpression="SET files = list_append(if_not_exists(files, :empty), :new)",
        ExpressionAttributeValues={
            ":empty": [], 
            ":new": [text_content, file_name]},
    )
    # except Exception as e: #pylint: disable=broad-exception-caught
    #     print(f"Error appending message to DB for {connection_id}: {e}")

def get_file(connection_id):
    response = file_table.get_item(
        Key= {"connectionId": connection_id}
    )
    item = response.get("Item")
    if item:
        return item["files"]
    else:
        return []
