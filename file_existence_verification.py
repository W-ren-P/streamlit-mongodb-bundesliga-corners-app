import os
import streamlit as st

secrets_path = os.path.expanduser("~/D:/Program Files (x86)/Python/Streamlit/.streamlit/secrets.toml")
##print(f"File exists: {os.path.exists(secrets_path)}")

# If you're in your Streamlit app directory, also try:
print(f"In current dir: {os.path.exists('.streamlit/secrets.toml')}")


# Check if we can access secrets
try:
    # This will only work if you're in a Streamlit app context
    # But let's see the raw file instead
    secrets_path = '.streamlit/secrets.toml'
    with open(secrets_path, 'r') as f:
        content = f.read()
        print("📄 Secrets file content (password hidden):")
        # Show content but mask the actual password
        lines = content.split('\n')
        for line in lines:
            if 'password' in line.lower():
                print("  password = '********'")
            else:
                print(f"  {line}")
except Exception as e:
    print(f"Couldn't read file: {e}")
