from .db_tools import save_file

def save_user_file(connection_id, apigw, file_bytes, file_name):
    save_file(connection_id, file_bytes, file_name)