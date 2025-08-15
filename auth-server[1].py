import os
import json
import hashlib
import psycopg2
import secrets
from datetime import datetime, timedelta
from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import logging
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Database configuration
DATABASE_URL = os.getenv('DATABASE_URL')
if not DATABASE_URL:
    raise ValueError("DATABASE_URL environment variable is required")

# SendGrid configuration
SENDGRID_API_KEY = os.getenv('SENDGRID_API_KEY')
if not SENDGRID_API_KEY:
    raise ValueError("SENDGRID_API_KEY environment variable is required")

FROM_EMAIL = "noreply@game.replit.dev"  # Change this to your verified sender

class GameAuthHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
    
    def do_GET(self):
        parsed_path = urlparse(self.path)
        
        if parsed_path.path == '/':
            # Serve the main game file
            self.serve_file('auth-game-complete.html', 'text/html')
        elif parsed_path.path.startswith('/api/load-progress/'):
            # Load game progress
            user_id = parsed_path.path.split('/')[-1]
            self.handle_load_progress(user_id)
        elif parsed_path.path == '/verify':
            # Handle email verification via URL
            query_params = parse_qs(parsed_path.query)
            token = query_params.get('token', [''])[0]
            self.handle_verify_email_url(token)
        else:
            # Serve static files
            super().do_GET()
    
    def do_POST(self):
        parsed_path = urlparse(self.path)
        
        if parsed_path.path == '/api/register':
            self.handle_register()
        elif parsed_path.path == '/api/verify-email':
            self.handle_verify_email()
        elif parsed_path.path == '/api/resend-verification':
            self.handle_resend_verification()
        elif parsed_path.path == '/api/login':
            self.handle_login()
        elif parsed_path.path == '/api/save-progress':
            self.handle_save_progress()
        else:
            self.send_error(404, "Not Found")
    
    def serve_file(self, filename, content_type):
        try:
            with open(filename, 'rb') as f:
                content = f.read()
            
            self.send_response(200)
            self.send_header('Content-Type', content_type)
            self.send_header('Content-Length', len(content))
            self.end_headers()
            self.wfile.write(content)
        except FileNotFoundError:
            self.send_error(404, "File not found")
    
    def get_post_data(self):
        content_length = int(self.headers.get('Content-Length', 0))
        if content_length > 0:
            post_data = self.rfile.read(content_length)
            return json.loads(post_data.decode('utf-8'))
        return {}
    
    def send_json_response(self, data, status=200):
        response = json.dumps(data).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', len(response))
        self.end_headers()
        self.wfile.write(response)
    
    def hash_password(self, password):
        return hashlib.sha256(password.encode()).hexdigest()
    
    def get_db_connection(self):
        return psycopg2.connect(DATABASE_URL)
    
    def send_verification_email(self, email, token):
        """Send verification email using SendGrid"""
        try:
            sg = SendGridAPIClient(SENDGRID_API_KEY)
            
            verification_url = f"https://{os.getenv('REPLIT_DOMAINS', 'localhost:5000').split(',')[0]}/verify?token={token}"
            
            html_content = f"""
            <html>
            <body style="font-family: Arial, sans-serif; background-color: #0f1419; color: #ffffff; padding: 20px;">
                <div style="max-width: 600px; margin: 0 auto; background-color: #1a2332; padding: 30px; border-radius: 10px;">
                    <h1 style="color: #00ff41; text-align: center; margin-bottom: 30px;">🎮 Dot Game Patvirtinimas</h1>
                    
                    <p style="font-size: 16px; line-height: 1.6; margin-bottom: 20px;">
                        Sveiki! Dėkojame už registraciją Dot Game žaidime.
                    </p>
                    
                    <p style="font-size: 16px; line-height: 1.6; margin-bottom: 30px;">
                        Norėdami patvirtinti savo el. paštą ir pradėti žaisti, spustelėkite žemiau esantį mygtuką:
                    </p>
                    
                    <div style="text-align: center; margin: 30px 0;">
                        <a href="{verification_url}" 
                           style="background-color: #00ff41; color: #0f1419; padding: 15px 30px; 
                                  text-decoration: none; border-radius: 5px; font-weight: bold; 
                                  font-size: 16px; display: inline-block;">
                            Patvirtinti El. Paštą
                        </a>
                    </div>
                    
                    <p style="font-size: 14px; color: #cccccc; margin-top: 30px;">
                        Jei mygtukas neveikia, nukopijuokite ir įklijuokite šią nuorodą į naršyklę:<br>
                        <a href="{verification_url}" style="color: #00ff41; word-break: break-all;">{verification_url}</a>
                    </p>
                    
                    <p style="font-size: 12px; color: #999999; margin-top: 30px; text-align: center;">
                        Šis patvirtinimo kodas galioja 24 valandas.
                    </p>
                </div>
            </body>
            </html>
            """
            
            message = Mail(
                from_email=FROM_EMAIL,
                to_emails=email,
                subject="🎮 Patvirtinkite savo el. paštą - Dot Game",
                html_content=html_content
            )
            
            sg.send(message)
            logger.info(f"Verification email sent to {email}")
            return True
            
        except Exception as e:
            logger.error(f"Email sending error: {e}")
            return False
    
    def handle_register(self):
        try:
            data = self.get_post_data()
            email = data.get('email', '').strip().lower()
            password = data.get('password', '')
            
            # Validation
            if not email or not password:
                self.send_json_response({'error': 'El. paštas ir slaptažodis privalomi'}, 400)
                return
            
            # Simple email validation
            if '@' not in email or '.' not in email.split('@')[1]:
                self.send_json_response({'error': 'Neteisingas el. pašto formatas'}, 400)
                return
            
            if len(password) < 6:
                self.send_json_response({'error': 'Slaptažodis turi būti bent 6 simbolių'}, 400)
                return
            
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            # Check if email exists
            cursor.execute('SELECT id FROM users WHERE email = %s', (email,))
            if cursor.fetchone():
                self.send_json_response({'error': 'Toks el. paštas jau užregistruotas'}, 400)
                cursor.close()
                conn.close()
                return
            
            # Generate verification token
            verification_token = secrets.token_urlsafe(32)
            token_expires = datetime.now() + timedelta(hours=24)
            
            # Create user
            password_hash = self.hash_password(password)
            cursor.execute(
                '''INSERT INTO users (email, password_hash, verification_token, token_expires_at) 
                   VALUES (%s, %s, %s, %s) RETURNING id''',
                (email, password_hash, verification_token, token_expires)
            )
            user_id = cursor.fetchone()[0]
            
            conn.commit()
            cursor.close()
            conn.close()
            
            # Try to send verification email, but always succeed registration
            email_sent = self.send_verification_email(email, verification_token)
            
            logger.info(f"User registered: {email} (ID: {user_id})")
            
            if email_sent:
                self.send_json_response({
                    'message': 'Registracija sėkminga! Patikrinkite savo el. paštą ir patvirtinkite paskyrą.',
                    'email': email
                })
            else:
                # Show token for manual verification when email fails
                self.send_json_response({
                    'message': f'Registracija sėkminga! El. laiškas nepavyko išsiųsti. Įveskite šį kodą patvirtinimui: {verification_token}',
                    'email': email,
                    'manual_token': verification_token
                })
            
        except Exception as e:
            logger.error(f"Registration error: {e}")
            self.send_json_response({'error': 'Serverio klaida'}, 500)
    
    def handle_verify_email(self):
        try:
            data = self.get_post_data()
            token = data.get('token', '').strip()
            
            if not token:
                self.send_json_response({'error': 'Patvirtinimo kodas privalomas'}, 400)
                return
            
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            # Find user by token and check expiry
            cursor.execute(
                '''SELECT id, email FROM users 
                   WHERE verification_token = %s AND token_expires_at > %s AND email_verified = FALSE''',
                (token, datetime.now())
            )
            user = cursor.fetchone()
            
            if not user:
                cursor.close()
                conn.close()
                self.send_json_response({'error': 'Neteisingas arba pasenęs patvirtinimo kodas'}, 400)
                return
            
            user_id, email = user
            
            # Mark email as verified
            cursor.execute(
                '''UPDATE users SET email_verified = TRUE, verification_token = NULL, token_expires_at = NULL 
                   WHERE id = %s''',
                (user_id,)
            )
            
            conn.commit()
            cursor.close()
            conn.close()
            
            logger.info(f"Email verified for user: {email} (ID: {user_id})")
            self.send_json_response({
                'message': 'El. paštas sėkmingai patvirtintas! Dabar galite prisijungti.',
                'user_id': user_id
            })
            
        except Exception as e:
            logger.error(f"Email verification error: {e}")
            self.send_json_response({'error': 'Serverio klaida'}, 500)
    
    def handle_resend_verification(self):
        try:
            data = self.get_post_data()
            email = data.get('email', '').strip().lower()
            
            if not email:
                self.send_json_response({'error': 'El. paštas privalomas'}, 400)
                return
            
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            # Find unverified user
            cursor.execute(
                'SELECT id, verification_token FROM users WHERE email = %s AND email_verified = FALSE',
                (email,)
            )
            user = cursor.fetchone()
            
            if not user:
                cursor.close()
                conn.close()
                self.send_json_response({'error': 'Vartotojas nerastas arba jau patvirtintas'}, 400)
                return
            
            user_id, existing_token = user
            
            # Generate new token if needed
            if not existing_token:
                new_token = secrets.token_urlsafe(32)
                token_expires = datetime.now() + timedelta(hours=24)
                cursor.execute(
                    'UPDATE users SET verification_token = %s, token_expires_at = %s WHERE id = %s',
                    (new_token, token_expires, user_id)
                )
                conn.commit()
                token_to_send = new_token
            else:
                token_to_send = existing_token
            
            cursor.close()
            conn.close()
            
            # Try to send email, but don't fail if it doesn't work
            email_sent = self.send_verification_email(email, token_to_send)
            
            if email_sent:
                self.send_json_response({'message': 'Patvirtinimo kodas išsiųstas iš naujo'})
            else:
                # Show the token for manual entry when email fails
                self.send_json_response({
                    'message': f'El. laiškas nepavyko išsiųsti. Rankiniu būdu įveskite kodą: {token_to_send}',
                    'manual_token': token_to_send
                })
            
        except Exception as e:
            logger.error(f"Resend verification error: {e}")
            self.send_json_response({'error': 'Serverio klaida'}, 500)
    
    def handle_verify_email_url(self, token):
        """Handle email verification via URL (GET request)"""
        try:
            if not token:
                self.serve_verification_page('Neteisingas patvirtinimo kodas', False)
                return
            
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            # Find user by token and check expiry
            cursor.execute(
                '''SELECT id, email FROM users 
                   WHERE verification_token = %s AND token_expires_at > %s AND email_verified = FALSE''',
                (token, datetime.now())
            )
            user = cursor.fetchone()
            
            if not user:
                cursor.close()
                conn.close()
                self.serve_verification_page('Neteisingas arba pasenęs patvirtinimo kodas', False)
                return
            
            user_id, email = user
            
            # Mark email as verified
            cursor.execute(
                '''UPDATE users SET email_verified = TRUE, verification_token = NULL, token_expires_at = NULL 
                   WHERE id = %s''',
                (user_id,)
            )
            
            conn.commit()
            cursor.close()
            conn.close()
            
            logger.info(f"Email verified via URL for user: {email} (ID: {user_id})")
            self.serve_verification_page('El. paštas sėkmingai patvirtintas! Dabar galite prisijungti į žaidimą.', True)
            
        except Exception as e:
            logger.error(f"Email verification URL error: {e}")
            self.serve_verification_page('Serverio klaida', False)
    
    def serve_verification_page(self, message, success):
        """Serve a verification result page"""
        html = f"""
        <!DOCTYPE html>
        <html lang="lt">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Email Patvirtinimas - Dot Game</title>
            <style>
                body {{
                    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                    background: linear-gradient(135deg, #0f1419 0%, #1a2332 100%);
                    color: white;
                    margin: 0;
                    padding: 20px;
                    min-height: 100vh;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                }}
                .container {{
                    background: rgba(26, 35, 50, 0.9);
                    padding: 40px;
                    border-radius: 15px;
                    text-align: center;
                    max-width: 500px;
                    box-shadow: 0 10px 30px rgba(0, 0, 0, 0.3);
                }}
                .success {{ color: #00ff41; }}
                .error {{ color: #ff4757; }}
                .icon {{ font-size: 64px; margin-bottom: 20px; }}
                h1 {{ margin-bottom: 20px; }}
                .button {{
                    display: inline-block;
                    background: #00ff41;
                    color: #0f1419;
                    padding: 12px 24px;
                    border-radius: 5px;
                    text-decoration: none;
                    font-weight: bold;
                    margin-top: 20px;
                    transition: all 0.3s;
                }}
                .button:hover {{ background: #00e63b; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="icon">{'🎮' if success else '❌'}</div>
                <h1 class="{'success' if success else 'error'}">
                    {'Sėkmė!' if success else 'Klaida'}
                </h1>
                <p>{message}</p>
                {f'<a href="/" class="button">Eiti į žaidimą</a>' if success else '<a href="/" class="button">Grįžti</a>'}
            </div>
        </body>
        </html>
        """
        
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', len(html.encode('utf-8')))
        self.end_headers()
        self.wfile.write(html.encode('utf-8'))
    
    def handle_login(self):
        try:
            data = self.get_post_data()
            email = data.get('email', '').strip().lower()
            password = data.get('password', '')
            
            if not email or not password:
                self.send_json_response({'error': 'El. paštas ir slaptažodis privalomi'}, 400)
                return
            
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            # Check credentials and email verification
            password_hash = self.hash_password(password)
            cursor.execute(
                'SELECT id, email, email_verified FROM users WHERE email = %s AND password_hash = %s',
                (email, password_hash)
            )
            user = cursor.fetchone()
            
            cursor.close()
            conn.close()
            
            if not user:
                self.send_json_response({'error': 'Neteisingas el. paštas arba slaptažodis'}, 401)
                return
            
            user_id, user_email, email_verified = user
            
            if not email_verified:
                self.send_json_response({'error': 'El. paštas dar nepatvirtintas. Patikrinkite savo el. paštą.'}, 401)
                return
            
            logger.info(f"User logged in: {email} (ID: {user_id})")
            self.send_json_response({
                'message': 'Prisijungimas sėkmingas',
                'id': user_id,
                'email': user_email
            })
                
        except Exception as e:
            logger.error(f"Login error: {e}")
            self.send_json_response({'error': 'Serverio klaida'}, 500)
    
    def handle_save_progress(self):
        try:
            data = self.get_post_data()
            user_id = data.get('userId')
            game_data = data.get('gameData')
            
            if not user_id or not game_data:
                self.send_json_response({'error': 'Trūksta duomenų'}, 400)
                return
            
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            # Upsert game progress
            cursor.execute('''
                INSERT INTO game_progress (user_id, game_data, updated_at)
                VALUES (%s, %s, %s)
                ON CONFLICT (user_id)
                DO UPDATE SET 
                    game_data = EXCLUDED.game_data,
                    updated_at = EXCLUDED.updated_at
            ''', (user_id, json.dumps(game_data), datetime.now()))
            
            conn.commit()
            cursor.close()
            conn.close()
            
            logger.info(f"Progress saved for user ID: {user_id}")
            self.send_json_response({'message': 'Progress išsaugotas'})
            
        except Exception as e:
            logger.error(f"Save progress error: {e}")
            self.send_json_response({'error': 'Išsaugojimo klaida'}, 500)
    
    def handle_load_progress(self, user_id):
        try:
            if not user_id.isdigit():
                self.send_json_response({'error': 'Neteisingas vartotojo ID'}, 400)
                return
            
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute(
                'SELECT game_data FROM game_progress WHERE user_id = %s',
                (int(user_id),)
            )
            result = cursor.fetchone()
            
            cursor.close()
            conn.close()
            
            if result:
                logger.info(f"Progress loaded for user ID: {user_id}")
                self.send_json_response({'gameData': result[0]})
            else:
                self.send_json_response({'gameData': None})
                
        except Exception as e:
            logger.error(f"Load progress error: {e}")
            self.send_json_response({'error': 'Užkrovimo klaida'}, 500)

def init_database():
    """Initialize database tables"""
    try:
        conn = psycopg2.connect(DATABASE_URL)
        cursor = conn.cursor()
        
        # Create users table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                email VARCHAR(255) UNIQUE NOT NULL,
                password_hash VARCHAR(64) NOT NULL,
                email_verified BOOLEAN DEFAULT FALSE,
                verification_token VARCHAR(64),
                token_expires_at TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create game_progress table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS game_progress (
                id SERIAL PRIMARY KEY,
                user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
                game_data JSONB NOT NULL,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id)
            )
        ''')
        
        # Create index for faster lookups
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_game_progress_user_id 
            ON game_progress(user_id)
        ''')
        
        conn.commit()
        cursor.close()
        conn.close()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Database initialization error: {e}")

def run_server():
    port = int(os.getenv('PORT', 5000))
    
    # Initialize database
    init_database()
    
    server = HTTPServer(('0.0.0.0', port), GameAuthHandler)
    logger.info(f"Game server running on http://0.0.0.0:{port}")
    logger.info("Features: Authentication, Progress Saving, Full Game")
    
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        logger.info("Server stopped")
        server.server_close()

if __name__ == '__main__':
    run_server()