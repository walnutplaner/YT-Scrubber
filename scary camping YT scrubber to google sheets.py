import os
from googleapiclient.discovery import build
from youtube_transcript_api import YouTubeTranscriptApi
from google.oauth2 import service_account
from googleapiclient.errors import HttpError
from googleapiclient.discovery import build as gbuild
import pandas as pd

# ===== CONFIG =====
YOUTUBE_API_KEY = "YOUR_YOUTUBE_API_KEY"
SERVICE_ACCOUNT_FILE = "google_sheets_key.json"  # your downloaded JSON key file
SPREADSHEET_ID = "YOUR_SPREADSHEET_ID"  # from your Google Sheets URL

KEYWORDS = [
    "haunted camping",
    "camping nightmares",
    "scary woods",
    "scary camping",
    "ghost in camp",
    "paranormal camping",
    "creepy campsite",
    "campfire chilling",
    "abandoned campsite",
    "forest ghost sighting",
    "ring doorbell ghost",
    "scary forest",
    "camping horror story"
]

# Google Sheets API scopes
SCOPES = ['https://www.googleapis.com/auth/spreadsheets']

# Authenticate Google Sheets API
creds = service_account.Credentials.from_service_account_file(
    SERVICE_ACCOUNT_FILE, scopes=SCOPES)
sheets_service = gbuild('sheets', 'v4', credentials=creds)

# YouTube API client
youtube = build('youtube', 'v3', developerKey=YOUTUBE_API_KEY)

def search_youtube_videos(query, max_results=10):
    try:
        request = youtube.search().list(
            q=query,
            part='snippet',
            type='video',
            maxResults=max_results,
            safeSearch='moderate'
        )
        response = request.execute()
        return response.get('items', [])
    except HttpError as e:
        print(f"Error during YouTube search: {e}")
        return []

def get_transcript(video_id):
    try:
        transcript_list = YouTubeTranscriptApi.get_transcript(video_id)
        full_text = " ".join([t['text'] for t in transcript_list])
        return full_text
    except:
        return ""

def write_to_google_sheet(data_rows):
    # Prepare data with header
    header = ["Video Title", "Video URL", "Channel Name", "Published Date",
              "View Count", "Description", "Transcript Snippet", "Keyword Matched"]
    values = [header] + data_rows

    # Clear existing data
    sheets_service.spreadsheets().values().clear(
        spreadsheetId=SPREADSHEET_ID,
        range="Videos!A1:H1000"
    ).execute()

    # Write new data
    sheets_service.spreadsheets().values().update(
        spreadsheetId=SPREADSHEET_ID,
        range="Videos!A1",
        valueInputOption="RAW",
        body={"values": values}
    ).execute()

def main():
    all_results = []
    seen_video_ids = set()

    for keyword in KEYWORDS:
        print(f"Searching for keyword: {keyword}")
        videos = search_youtube_videos(keyword)

        for video in videos:
            video_id = video['id']['videoId']
            if video_id in seen_video_ids:
                continue
            seen_video_ids.add(video_id)

            snippet = video['snippet']
            title = snippet['title']
            channel = snippet['channelTitle']
            published_at = snippet['publishedAt']
            description = snippet.get('description', '')
            url = f"https://www.youtube.com/watch?v={video_id}"

            # Try to get view count
            try:
                stats_request = youtube.videos().list(
                    part="statistics",
                    id=video_id
                )
                stats_response = stats_request.execute()
                stats = stats_response['items'][0]['statistics']
                view_count = stats.get('viewCount', '0')
            except:
                view_count = '0'

            transcript = get_transcript(video_id)
            snippet_transcript = (transcript[:197] + "...") if transcript else "No transcript available"

            all_results.append([
                title,
                url,
                channel,
                published_at,
                view_count,
                description,
                snippet_transcript,
                keyword
            ])

    if all_results:
        print(f"Writing {len(all_results)} entries to Google Sheet...")
        write_to_google_sheet(all_results)
        print("Done! Check your Google Sheet.")
    else:
        print("No results found.")

if __name__ == "__main__":
    main()
