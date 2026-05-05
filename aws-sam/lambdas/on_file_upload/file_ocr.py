"""API CALL PARAPHRASER - Pydantic I/O"""

from .pydantic_types.pydantic_models import ConversePayload
import boto3
MODEL_ID = "amazon.nova-2-lite-v1"

def ocr(image_bytes) -> str:
    # Initialize the Textract client
    # Ensure your AWS credentials are configured in your environment or via the AWS CLI
    client = boto3.client('textract', region_name='us-east-1') # Use your desired region

    # Path to your local document file (e.g., 'document.jpg' or 'document.png')
    # document_path = 'your-document.jpg' 

    # Open the file and read the bytes
    # with open(document_path, 'rb') as document:
        # image_bytes = bytearray(document.read())

    # Call the Textract API
    response = client.detect_document_text(
        Document={'Bytes': image_bytes}
    )

    # Process and print the detected text
    print("Detected Text:")
    
    for block in response['Blocks']:
        if block['BlockType'] == 'LINE':
            print(block['Text'])

    # You can also use the amazon-textract-textractor library for easier post-processing
    # pip install amazon-textract-textractor

    return response['Blocks']