# Bleblubla IAC - App Directory

This directory contains the source code for Lambda functions and layers of the project.

## Structure

```
app/
├── function/           # Lambda function code
│   └── lambda_function.py
└── layer/             # Shared layer code
    ├── python/        # Python modules for the layer
    │   ├── utils.py
    │   └── dynamodb_utils.py
    └── requirements.txt  # ONLY here - all dependencies
```

## Function

The main Lambda function (`lambda_function.py`) implements a complete CRUD for user management:

- **GET** `/users` - Get all users
- **GET** `/users/{id}` - Get a specific user
- **POST** `/users` - Create a new user
- **PUT** `/users/{id}` - Update an existing user
- **DELETE** `/users/{id}` - Delete a user

### Required environment variables:
- `DYNAMODB_TABLE_NAME` - DynamoDB table name
- `AWS_REGION` - AWS region

## Layer

The layer contains shared utilities:

### `utils.py`
- `create_response()` - Create standard HTTP responses
- `log_event()` - Event logging
- `validate_required_fields()` - Required field validation
- `get_timestamp()` - Get current timestamp

### `dynamodb_utils.py`
- `DynamoDBManager` - Class for CRUD operations with DynamoDB

## Deployment

The code in these directories will be packaged and deployed by Terraform using the modules defined in `/terraform/modules/main/`.

**Important**: 
- ✅ Dependencies (boto3, etc.) are **ONLY in the layer** (`layer/requirements.txt`)
- ✅ The Lambda function **DOES NOT need** `requirements.txt` because it uses the layer
- ✅ The layer is shared between multiple functions if necessary

## Local Testing

To test locally:

1. Install dependencies:
   ```bash
   pip install -r layer/requirements.txt
   ```

2. Run the function:
   ```bash
   cd function
   python lambda_function.py
   ```
