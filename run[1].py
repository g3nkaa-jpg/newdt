#!/usr/bin/env python3
"""
Production run script for the Dot Game
Optimized for Replit deployment with proper port handling
"""
import http.server
import socketserver
import os
import sys

def main():
    # Use PORT from environment (Replit sets this for deployments)
    # If no PORT is set, use 8080 for production compatibility
    PORT = int(os.environ.get('PORT', 8080))
    HOST = "0.0.0.0"
    
    # Change to the directory containing this script
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    
    class MyHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
        def end_headers(self):
            # Add cache control headers
            self.send_header('Cache-Control', 'no-cache, no-store, must-revalidate')
            self.send_header('Pragma', 'no-cache')
            self.send_header('Expires', '0')
            super().end_headers()
        
        def do_GET(self):
            # Handle root path explicitly
            if self.path == '/':
                self.path = '/index.html'
            return super().do_GET()
    
    # Create and start the server
    with socketserver.TCPServer((HOST, PORT), MyHTTPRequestHandler) as httpd:
        print(f"🎮 Dot Game Server starting on http://{HOST}:{PORT}")
        print("Server is ready to handle requests...")
        httpd.serve_forever()

if __name__ == "__main__":
    main()