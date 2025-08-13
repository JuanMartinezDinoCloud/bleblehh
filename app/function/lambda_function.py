"""
Simple Lambda function Hello World that uses the Layer
"""
import json

try:
    from utils import hello_from_layer, get_timestamp, format_response
    from dynamodb_utils import SimpleDBUtil
    layer_available = True
except ImportError:
    print("Layer not available. Running in local mode.")
    layer_available = False

def lambda_handler(event, context):
    """
    Simple Lambda function that returns Hello World using the layer
    
    Args:
        event: Lambda event
        context: Lambda context
    
    Returns:
        HTTP response with Hello World
    """
    if layer_available:
        layer_message = hello_from_layer()
        timestamp = get_timestamp()
        
        db_util = SimpleDBUtil("hello-world-table")
        db_info = db_util.simulate_operation("GET")
        
        response_body = format_response(
            message=f"Hello World! {layer_message}",
            status="success"
        )
        response_body["db_simulation"] = db_info
        response_body["event_info"] = {
            "method": event.get('httpMethod', 'UNKNOWN'),
            "path": event.get('path', '/'),
            "timestamp": timestamp
        }
    else:
        response_body = {
            "message": "Hello World! (without layer)",
            "status": "success",
            "event_info": {
                "method": event.get('httpMethod', 'UNKNOWN'),
                "path": event.get('path', '/')
            }
        }
    
    return {
        'statusCode': 200,
        'headers': {
            'Content-Type': 'application/json',
            'Access-Control-Allow-Origin': '*',
            'Access-Control-Allow-Methods': 'GET, POST, PUT, DELETE',
            'Access-Control-Allow-Headers': 'Content-Type'
        },
        'body': json.dumps(response_body, indent=2)
    }

if __name__ == "__main__":
    test_event = {
        'httpMethod': 'GET',
        'path': '/hello',
        'queryStringParameters': None,
        'body': None
    }
    
    class MockContext:
        def __init__(self):
            self.function_name = "hello-world-function"
            self.aws_request_id = "test-request-123"
    
    result = lambda_handler(test_event, MockContext())
    print(json.dumps(result, indent=2))
