"""
app.py
=======
FastAPI application — routes, SSE streaming, file download.

Endpoints:
  GET  /              — serve the main HTML UI
  POST /scrape        — start a scraping job, return job_id
  GET  /stream/{id}   — SSE stream for real-time lead updates
  GET  /download/{f}  — download the generated CSV file
"""

import asyncio
import csv
import json
import os
import uuid
from datetime import datetime

import aiohttp
from fastapi import BackgroundTasks, FastAPI, Request
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

from scraper_core import lead_generator

app = FastAPI(title="Limbu AI Lead Scraper")

# Mount static files and templates
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# In-memory store for active job queues — maps job_id -> asyncio.Queue
active_jobs: dict[str, asyncio.Queue] = {}

# CSV column order for output files
CSV_COLUMNS = [
    "priority_label", "priority_score",
    "name", "category", "address",
    "rating", "total_reviews",
    "has_website", "website",
    "photo_count", "has_hours", "has_phone", "phone",
    "social_media_count", "social_platforms_found",
    "facebook", "instagram", "youtube",
    "weakness_summary", "lead_summary", "personalized_pitch",
    "gmb_url", "types", "open_now",
]

# Available business categories shown in the UI
AVAILABLE_CATEGORIES = [
    "school", "coaching center", "restaurant",
    "hotel", "salon", "clinic", "gym",
]


class ScrapeRequest(BaseModel):
    """Request body for starting a scrape job."""
    location: str
    location_lat: float
    location_lng: float
    radius: int
    max_results: int
    categories: list[str]


@app.get("/")
async def index(request: Request):
    """Serve the main UI page."""
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"categories": AVAILABLE_CATEGORIES}
    )


@app.post("/scrape")
async def start_scrape(body: ScrapeRequest, background_tasks: BackgroundTasks):
    """
    Start a new scraping job.
    Creates a queue for SSE updates and runs the scraper as a background task.
    Returns a job_id that the client uses to connect to the SSE stream.
    """
    job_id = str(uuid.uuid4())
    queue: asyncio.Queue = asyncio.Queue()
    active_jobs[job_id] = queue

    # Prepare output file paths
    os.makedirs("output", exist_ok=True)
    timestamp   = datetime.now().strftime("%Y%m%d_%H%M")
    output_file = f"output/leads_{timestamp}.csv"

    # Initialize CSV with headers
    with open(output_file, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS, extrasaction="ignore")
        writer.writeheader()

    background_tasks.add_task(
        run_scraper_job,
        job_id, queue, output_file, body,
    )

    return {"job_id": job_id, "output_file": output_file}


async def run_scraper_job(
    job_id: str,
    queue: asyncio.Queue,
    output_file: str,
    body: ScrapeRequest,
):
    """
    Background task that runs the full scraping pipeline.
    Pushes SSE events to the queue after each lead is processed.
    """
    total = 0

    try:
        async for lead in lead_generator(
            location=body.location,
            location_lat=body.location_lat,
            location_lng=body.location_lng,
            radius=body.radius,
            categories=body.categories,
            max_results=body.max_results,
        ):
            # Write lead to CSV immediately
            with open(output_file, "a", newline="", encoding="utf-8-sig") as f:
                writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS, extrasaction="ignore")
                writer.writerow(lead)

            total += 1

            # Push lead event to SSE queue
            await queue.put({
                "type":  "lead",
                "data":  {
                    "name":           lead.get("name"),
                    "category":       lead.get("category"),
                    "priority_label": lead.get("priority_label"),
                    "priority_score": lead.get("priority_score"),
                    "address":        lead.get("address"),
                    "rating":         lead.get("rating"),
                    "total_reviews":  lead.get("total_reviews"),
                    "weakness":       lead.get("weakness_summary", ""),
                },
                "total": total,
            })

        # Signal completion with download filename
        await queue.put({
            "type":     "done",
            "total":    total,
            "filename": os.path.basename(output_file),
        })

    except Exception as e:
        await queue.put({"type": "error", "message": str(e)})

    finally:
        # Clean up job from memory after a delay
        await asyncio.sleep(300)
        active_jobs.pop(job_id, None)


@app.get("/stream/{job_id}")
async def stream_events(job_id: str):
    """
    SSE endpoint — streams lead events to the browser in real time.
    Each event is a JSON-encoded dict pushed as the scraper processes leads.
    """
    queue = active_jobs.get(job_id)
    if not queue:
        return {"error": "Job not found"}

    async def event_stream():
        while True:
            event = await queue.get()
            yield f"data: {json.dumps(event)}\n\n"
            if event["type"] in ("done", "error"):
                break

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@app.get("/download/{filename}")
async def download_csv(filename: str):
    """Serve the generated CSV file for download."""
    filepath = f"output/{filename}"
    if not os.path.exists(filepath):
        return {"error": "File not found"}
    return FileResponse(
        path=filepath,
        filename=filename,
        media_type="text/csv",
    )
