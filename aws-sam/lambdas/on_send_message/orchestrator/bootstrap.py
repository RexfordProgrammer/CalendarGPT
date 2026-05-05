import importlib

# Import your package module WITH package context
mod = importlib.import_module("on_send_message.lambda_function")

# Expose handler for Lambda
lambda_handler = mod.lambda_handler
