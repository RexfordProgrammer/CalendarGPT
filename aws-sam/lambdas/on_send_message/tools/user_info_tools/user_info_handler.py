from typing import List
import boto3
from typing import List

dynamodb = boto3.resource("dynamodb")
messages_table = dynamodb.Table("userinfo")

def append_to_life_domain(
    username: str,
    life_domain: str,
    message_to_append: str
) -> None:
    try:
        messages_table.update_item(
            Key={
                "username": username,
                "lifeDomain": life_domain,
            },
            UpdateExpression="""
                SET messages = list_append(
                    if_not_exists(messages, :empty),
                    :new
                )
            """,
            ExpressionAttributeValues={
                ":empty": [],
                ":new": [message_to_append],
            },
        )
    except Exception as e:
        print(f"Error appending message to DB: {e}")


def get_life_domain(
    username: str,
    life_domain: str,
) -> List[str]:
    resp = messages_table.get_item(
        Key={
            "username": username,
            "lifeDomain": life_domain,
        }
    )

    messages = resp.get("Item", {}).get("messages", [])
    return messages

if __name__ == "__main__":
    # append_to_life_domain("rex","dailyTasks","Check Email")
    print(get_life_domain("rex","dailyTasks"))