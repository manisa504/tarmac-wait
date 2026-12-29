#!/bin/bash
# Creates every part of the live test. Usage: PROJECT=<id> live/create.sh   Everything it makes is removed by live/delete.sh.
set -euo pipefail
: "${PROJECT:?set PROJECT}"; REGION=us-central1; export CLOUDSDK_CORE_DISABLE_PROMPTS=1 CLOUDSDK_CORE_PROJECT=$PROJECT
IMAGE=$REGION-docker.pkg.dev/$PROJECT/tarmac-live/service:1
gcloud services enable firestore.googleapis.com
gcloud iam service-accounts create tarmac-live-run --display-name="Tarmac Wait live test, service"
gcloud iam service-accounts create tarmac-live-push --display-name="Tarmac Wait live test, message delivery"
gcloud firestore databases create --database=tarmac-live --location=$REGION --type=firestore-native
gcloud artifacts repositories create tarmac-live --repository-format=docker --location=$REGION
DOCKER_HOST=$(docker context inspect --format '{{.Endpoints.docker.Host}}'); export DOCKER_HOST
CONFIG=$(mktemp -d); trap 'rm -rf "$CONFIG"' EXIT  # the login is kept only while the image is sent
gcloud auth print-access-token | docker --config "$CONFIG" login -u oauth2accesstoken --password-stdin https://$REGION-docker.pkg.dev
docker tag tarmac-live:1 "$IMAGE"; docker --config "$CONFIG" push -q "$IMAGE"
sleep 20  # new accounts need a moment before they can receive a role
gcloud projects add-iam-policy-binding "$PROJECT" --member="serviceAccount:tarmac-live-run@$PROJECT.iam.gserviceaccount.com" --role=roles/datastore.user \
  --condition="expression=resource.name=='projects/$PROJECT/databases/tarmac-live',title=tarmac-live-only" --format=none
gcloud run deploy tarmac-live --image="$IMAGE" --region=$REGION --service-account="tarmac-live-run@$PROJECT.iam.gserviceaccount.com" --set-env-vars=DATABASE=tarmac-live \
  --no-allow-unauthenticated --min-instances=0 --max-instances=1 --concurrency=1 --cpu=1 --memory=1Gi --timeout=60
gcloud run services add-iam-policy-binding tarmac-live --region=$REGION --member="serviceAccount:tarmac-live-push@$PROJECT.iam.gserviceaccount.com" --role=roles/run.invoker --format=none
gcloud pubsub topics create tarmac-live --message-storage-policy-allowed-regions=$REGION
gcloud pubsub subscriptions create tarmac-live --topic=tarmac-live --enable-message-ordering --ack-deadline=60 --message-retention-duration=1h --min-retry-delay=1s --max-retry-delay=10s \
  --push-endpoint="$(gcloud run services describe tarmac-live --region=$REGION --format='value(status.url)')" --push-auth-service-account="tarmac-live-push@$PROJECT.iam.gserviceaccount.com"
