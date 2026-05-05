from typing import List
import boto3

dynamodb = boto3.resource("dynamodb")
user_info_table = dynamodb.Table("userinfo")


def append_to_life_domain(
    username: str,
    life_domain: str,
    value: str,
) -> None:
    """
    Append a value to a life domain list for a user.
    """
    user_info_table.update_item(
        Key={
            "username": username,
            "lifeDomain": life_domain,
        },
        UpdateExpression="""
            SET entries = list_append(
                if_not_exists(entries, :empty),
                :new
            )
        """,
        ExpressionAttributeValues={
            ":empty": [],
            ":new": [value],
        },
    )


def get_life_domain(
    username: str,
    life_domain: str,
) -> List[str]:
    """
    Retrieve the list for a specific life domain.
    """
    resp = user_info_table.get_item(
        Key={
            "username": username,
            "lifeDomain": life_domain,
        }
    )

    # Updated to match the new 'entries' keyword
    return resp.get("Item", {}).get("entries", [])