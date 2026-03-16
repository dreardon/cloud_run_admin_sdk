# Google Cloud Identity Group Membership Lister

This is a simple Cloud Run service that exposes an endpoint to list the Google Workspace (Cloud Identity) group memberships of a given user using the Google Workspace Admin SDK.

## Prerequisites & Setup Instructions

To deploy and use this service, follow these steps:

### 1. Enable Required APIs
In your Google Cloud Project, enable the Admin SDK API, Cloud Run API as well as the other APIs necessary to build your application:
```bash
export PROJECT_ID=$(gcloud config get-value project)

gcloud services enable admin.googleapis.com --project $PROJECT_ID
gcloud services enable run.googleapis.com --project $PROJECT_ID
gcloud services enable cloudbuild.googleapis.com --project $PROJECT_ID
gcloud services enable cloudresourcemanager.googleapis.com  --project $PROJECT_ID
```

### 2. Create a Service Account
Create a dedicated Service Account for this Cloud Run service:
```bash
export SA_NAME="group-reader-sa"
export SA_EMAIL="${SA_NAME}@${PROJECT_ID}.iam.gserviceaccount.com"

gcloud iam service-accounts create $SA_NAME \
    --description="Service account for Cloud Run to read group memberships" \
    --display-name="Group Reader SA" \
    --project=$PROJECT_ID

export USER_EMAIL=$(gcloud config get-value account)
gcloud iam service-accounts add-iam-policy-binding $SA_EMAIL \
    --member="user:${USER_EMAIL}" \
    --role="roles/iam.serviceAccountUser"
```

### 3. Grant Admin Console Permissions (Google Workspace)
You need to grant this service account permission to read groups in your Google Workspace / Cloud Identity environment.

1. Go to the [Google Workspace Admin Console](https://admin.google.com).
2. Navigate to **Account** > **Admin roles**.
3. You can either use the pre-built **Groups Reader** role or create a Custom Role with the `Admin API > Groups > Read` privilege.
4. Click on the role (e.g., Groups Reader).
5. Click **Assign service accounts** (or "Assign members" and make sure you can enter a service account email).
6. Enter the Service Account email address (`group-reader-sa@<your-project>.iam.gserviceaccount.com`) and click **Assign Role**.

*Note: It may take a few minutes for the Workspace permissions to propagate.*

### 4. Deploy to Cloud Run
Deploy the application to Cloud Run from source. Cloud Run will automatically build the container for you using buildpacks.

```bash

gcloud projects add-iam-policy-binding  ${PROJECT_ID} \
--role="roles/storage.admin"  \
--member="serviceAccount:$PROJECT_NUMBER-compute@developer.gserviceaccount.com"

gcloud projects add-iam-policy-binding  ${PROJECT_ID} \
--role="roles/logging.logWriter"  \
--member="serviceAccount:$PROJECT_NUMBER-compute@developer.gserviceaccount.com"

gcloud projects add-iam-policy-binding  ${PROJECT_ID} \
--role="roles/logging.logWriter"  \
--member="serviceAccount:$PROJECT_NUMBER-compute@developer.gserviceaccount.com"

gcloud projects add-iam-policy-binding $PROJECT_ID \
--member="serviceAccount:$PROJECT_NUMBER-compute@developer.gserviceaccount.com" \
--role='roles/run.builder'

gcloud run deploy group-lister-service \
    --source . \
    --service-account $SA_EMAIL \
    --region us-central1 \
    --allow-unauthenticated 
```
*(Note: `--allow-unauthenticated` makes the endpoint public. In a real-world scenario, you should likely omit this flag and use IAM to control who can invoke the service).*

### 5. Test the Service
Once deployed, Cloud Run will provide a Service URL. You can test it by passing an email as a query parameter:

```bash
export SERVICE_URL=$(gcloud run services describe group-lister-service --region us-central1 --format='value(status.url)')

curl "${SERVICE_URL}/groups?email=user@yourdomain.com"
```

## How it works
- The service uses `google.auth.default()` which automatically detects the Service Account attached to the Cloud Run instance.
- It requests the `https://www.googleapis.com/auth/admin.directory.group.readonly` scope.
- Because the Service Account itself has been granted the Groups Reader role in the Admin Console, it has the authority to query the Directory API directly without needing Domain-Wide Delegation (impersonating a human admin).
