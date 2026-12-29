#!/bin/bash
# Deletes every part that live/create.sh made, and nothing else. Usage: PROJECT=<id> live/delete.sh
set -uo pipefail
: "${PROJECT:?set PROJECT}"; REGION=us-central1; export CLOUDSDK_CORE_DISABLE_PROMPTS=1 CLOUDSDK_CORE_PROJECT=$PROJECT
gcloud pubsub subscriptions delete tarmac-live
gcloud pubsub topics delete tarmac-live
gcloud run services delete tarmac-live --region=$REGION
gcloud artifacts repositories delete tarmac-live --location=$REGION
gcloud firestore databases delete --database=tarmac-live
gcloud projects remove-iam-policy-binding "$PROJECT" --member="serviceAccount:tarmac-live-run@$PROJECT.iam.gserviceaccount.com" --role=roles/datastore.user \
  --condition="expression=resource.name=='projects/$PROJECT/databases/tarmac-live',title=tarmac-live-only" --format=none
gcloud iam service-accounts delete "tarmac-live-run@$PROJECT.iam.gserviceaccount.com"
gcloud iam service-accounts delete "tarmac-live-push@$PROJECT.iam.gserviceaccount.com"
