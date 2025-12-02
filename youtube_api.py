import os
import pickle
import json
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from google.auth.transport.requests import Request

class YouTubeAPI:
    def __init__(self, config, account_name=None):
        self.config = config
        self.account_name = account_name
        self.youtube = None
        self.credentials = None
        self.SCOPES = ['https://www.googleapis.com/auth/youtube.upload',
                       'https://www.googleapis.com/auth/youtube.readonly']
        
        # Use account-specific token file if account_name provided
        if account_name:
            self.token_file = f'token_{account_name}.pickle'
        else:
            self.token_file = 'token.pickle'
        
        # Load existing credentials if available
        self.load_credentials()
    
    def load_credentials(self):
        """Load credentials from file if they exist"""
        if os.path.exists(self.token_file):
            with open(self.token_file, 'rb') as token:
                self.credentials = pickle.load(token)
            
            # Refresh if expired
            if self.credentials and self.credentials.expired and self.credentials.refresh_token:
                try:
                    self.credentials.refresh(Request())
                    self.save_credentials()
                    self.build_service()
                except:
                    self.credentials = None
            elif self.credentials and self.credentials.valid:
                self.build_service()
    
    def save_credentials(self):
        """Save credentials to file"""
        with open(self.token_file, 'wb') as token:
            pickle.dump(self.credentials, token)
    
    def build_service(self):
        """Build YouTube service"""
        if self.credentials:
            self.youtube = build('youtube', 'v3', credentials=self.credentials)
    
    def authenticate(self):
        """Authenticate with YouTube"""
        try:
            client_id = self.config.get("client_id", "").strip()
            client_secret = self.config.get("client_secret", "").strip()
            
            if not client_id or not client_secret:
                raise Exception("Client ID and Client Secret are required")
            
            # Create client config
            client_config = {
                "installed": {
                    "client_id": client_id,
                    "client_secret": client_secret,
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                    "redirect_uris": ["http://localhost"]
                }
            }
            
            # Save temporary client secrets file
            with open('client_secrets_temp.json', 'w') as f:
                json.dump(client_config, f)
            
            # Run OAuth flow
            flow = InstalledAppFlow.from_client_secrets_file(
                'client_secrets_temp.json',
                scopes=self.SCOPES
            )
            
            self.credentials = flow.run_local_server(port=8080)
            
            # Clean up temp file
            os.remove('client_secrets_temp.json')
            
            # Save credentials
            self.save_credentials()
            self.build_service()
            
            return True
            
        except Exception as e:
            print(f"Authentication error: {str(e)}")
            return False
    
    def test_connection(self):
        """Test connection to YouTube"""
        try:
            if not self.youtube:
                return None
            
            # Get channel info
            request = self.youtube.channels().list(
                part="snippet",
                mine=True
            )
            response = request.execute()
            
            if response.get("items"):
                channel_name = response["items"][0]["snippet"]["title"]
                return channel_name
            
            return None
            
        except Exception as e:
            print(f"Connection test error: {str(e)}")
            return None
    
    def upload_video(self, video_path, title, description, tags, privacy):
        """Upload video to YouTube"""
        try:
            if not self.youtube:
                raise Exception("Not authenticated. Please authenticate first.")
            
            if not os.path.exists(video_path):
                raise Exception(f"Video file not found: {video_path}")
            
            # Prepare video metadata
            body = {
                "snippet": {
                    "title": title,
                    "description": description,
                    "tags": tags,
                    "categoryId": "22"  # People & Blogs
                },
                "status": {
                    "privacyStatus": privacy,
                    "selfDeclaredMadeForKids": False
                }
            }
            
            # Create media upload
            media = MediaFileUpload(
                video_path,
                chunksize=1024*1024,  # 1MB chunks
                resumable=True
            )
            
            # Execute upload
            request = self.youtube.videos().insert(
                part="snippet,status",
                body=body,
                media_body=media
            )
            
            response = None
            while response is None:
                status, response = request.next_chunk()
                if status:
                    progress = int(status.progress() * 100)
                    print(f"Upload progress: {progress}%")
            
            video_id = response.get("id")
            return video_id
            
        except Exception as e:
            print(f"Upload error: {str(e)}")
            raise e

