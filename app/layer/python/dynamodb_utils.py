"""
Simple DynamoDB utilities (example only)
"""

class SimpleDBUtil:
    """
    Simple example class for the layer
    """
    
    def __init__(self, table_name=None):
        self.table_name = table_name or "example-table"
    
    def get_table_name(self):
        """
        Returns the table name
        """
        return self.table_name
    
    def simulate_operation(self, operation_type="GET"):
        """
        Simulates a database operation
        """
        return {
            "operation": operation_type,
            "table": self.table_name,
            "status": "simulated",
            "message": f"This is a simulated {operation_type} operation"
        }
