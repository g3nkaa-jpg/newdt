#!/usr/bin/env python3
"""
Simple HTTP server to serve the Dot Game on port 5000
"""
import http.server
import socketserver
import os
import sys

# For deployment, Replit sets PORT environment variable
# For development, use 8000
PORT = int(os.environ.get('PORT', 8000))
HOST = "0.0.0.0"

class MyHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Cache-Control', 'no-cache, no-store, must-revalidate')
        self.send_header('Pragma', 'no-cache')
        self.send_header('Expires', '0')
        super().end_headers()

def main():
    # Change to the directory containing this script
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    
    # Try multiple ports if the default is in use
    ports_to_try = [PORT, PORT + 1, PORT + 2, 3000, 5000]
    
    for port in ports_to_try:
        try:
            with socketserver.TCPServer((HOST, port), MyHTTPRequestHandler) as httpd:
                print(f"Serving Dot Game at http://{HOST}:{port}")
                print("Press Ctrl+C to stop the server")
                try:
                    httpd.serve_forever()
                except KeyboardInterrupt:
                    print("\nShutting down the server...")
                    httpd.shutdown()
                break
        except OSError as e:
            if e.errno == 98:  # Address already in use
                print(f"Port {port} is already in use, trying next port...")
                continue
            else:
                raise
    else:
        print("Could not find an available port to start the server")
        sys.exit(1)

if __name__ == "__main__":
    main()
