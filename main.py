import os
from flask import Flask, request, jsonify
from googleapiclient.discovery import build
import google.auth
from google.auth.exceptions import DefaultCredentialsError

app = Flask(__name__)

SCOPES = ['https://www.googleapis.com/auth/admin.directory.group.readonly']

def get_admin_service():
    """Builds and returns the Admin SDK Directory service using ADC."""
    try:
        credentials, _ = google.auth.default(scopes=SCOPES)
        service = build('admin', 'directory_v1', credentials=credentials)
        return service
    except DefaultCredentialsError as e:
        print(f"Failed to get default credentials: {e}")
        raise

@app.route('/groups', methods=['GET'])
def list_groups():
    email = request.args.get('email')
    if not email:
        return jsonify({"error": "Missing 'email' query parameter"}), 400

    try:
        service = get_admin_service()
        domain = email.split('@')[1] if '@' in email else None
        
        if domain:
            results = service.groups().list(userKey=email, domain=domain).execute()
        else:
            results = service.groups().list(userKey=email).execute()
            
        groups = results.get('groups', [])
        group_list = [{"id": g.get("id"), "email": g.get("email"), "name": g.get("name")} for g in groups]
        
        return jsonify({
            "user": email,
            "group_count": len(group_list),
            "groups": group_list
        }), 200

    except Exception as e:
        print(f"Error fetching groups for {email}: {e}")
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8080))
    app.run(debug=True, host='0.0.0.0', port=port)
