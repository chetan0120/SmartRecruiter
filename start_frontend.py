#!/usr/bin/env python3
"""
Simple script to serve the frontend files.
"""
import http.server
import socketserver
import os
import webbrowser
from pathlib import Path

PORT = 3000
FRONTEND_DIR = Path(__file__).parent / 'frontend'

class MyHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(FRONTEND_DIR), **kwargs)
    
    def end_headers(self):
        # Add CORS headers for API calls
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization')
        super().end_headers()

def main():
    os.chdir(FRONTEND_DIR)
    
    with socketserver.TCPServer(("", PORT), MyHTTPRequestHandler) as httpd:
        print("=" * 60)
        print("Frontend Server Starting")
        print("=" * 60)
        print(f"\nServing frontend on http://localhost:{PORT}")
        print(f"Frontend directory: {FRONTEND_DIR}")
        print("\nAvailable pages:")
        print("  - http://localhost:3000/index.html (Landing page)")
        print("  - http://localhost:3000/signup.html (Sign up)")
        print("  - http://localhost:3000/candidate-dashboard.html")
        print("  - http://localhost:3000/recruiter-dashboard.html")
        print("  - http://localhost:3000/assessment.html")
        print("\nBackend API: http://127.0.0.1:8000/api/")
        print("\nPress CTRL+C to stop the server")
        print("=" * 60)
        
        # Open browser automatically
        try:
            webbrowser.open(f'http://localhost:{PORT}/index.html')
        except:
            pass
        
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n\nServer stopped.")

if __name__ == '__main__':
    main()

