# Health & Digital Metrics Pipeline — Implementation Plan

## Overview

This project implements a data pipeline that ingests HealthKit and macOS Screen Time data, computes daily health and digital behavior metrics, calculates a personalized Valence Score, and displays the results in a dashboard.

The primary evaluation criteria for this assignment are:

* Data parsing from heterogeneous sources
* Cross-source metric computation
* Clean database schema design
* Correct score calculation
* Clear architecture and code organization

The application runs locally.

---

# Tech Stack

Backend

* Python
* FastAPI
* SQLAlchemy ORM
* PostgreSQL

Frontend

* React
* Material UI
* Recharts

Data Handling

* Python datetime
* zoneinfo timezone handling

---

# System Architecture

Data Flow

Raw JSON Files
↓
Ingestion Scripts
↓
PostgreSQL Raw Tables
↓
Normalization Layer
↓
Metric Computation
↓
Valence Score Calculation
↓
FastAPI REST API
↓
React Dashboard

---

# Data Sources

## HealthKit

File:

healthkit_export.json

Contains 90 days of data.

Includes:

* Sleep intervals (Core, Deep, REM, Awake)
* Step count (hourly)
* Active energy burned (hourly)
* Exercise minutes (hourly)
* Resting heart rate (daily)

---

## Screen Time

File:

screentime_log.json

Contains application sessions.

Each session contains:

* bundleId
* device
* startTime
* endTime
* durationSeconds
* optional browser URL visits

Browser sessions may include multiple URL visits.

---

# Time Handling

All timestamps should be stored in UTC.

Local time must be computed using the timezone field from HealthKit events.

Daily and hourly aggregations must use **local time**.

---

# Database Schema

## raw_healthkit_events

Stores raw HealthKit events.

Fields

* id
* source_event_id
* event_type
* start_time_utc
* end_time_utc
* timezone
* value
* unit
* sleep_phase
* raw_json

---

## raw_screentime_sessions

Stores Screen Time sessions.

Fields

* id
* source_device_id
* bundle_id
* platform
* start_time_utc
* end_time_utc
* duration_seconds
* raw_json

---

## raw_screentime_url_visits

Stores browser URL visits.

Fields

* id
* session_id
* url
* domain
* title
* visit_time_utc
* duration_seconds
* raw_json

---

## normalized_app_usage_events

Unified usage events across apps and browser visits.

Fields

* id
* start_time_utc
* end_time_utc
* duration_seconds
* platform
* source_type
* raw_bundle_id
* app_name
* domain
* is_social_media

---

## daily_body_metrics

Fields

* date
* sleep_start_time
* sleep_end_time
* sleep_duration_minutes
* step_count
* active_energy_kcal
* exercise_minutes
* resting_heart_rate

---

## daily_digital_metrics

Fields

* date
* wake_to_first_screen_minutes
* mid_sleep_phone_use_minutes
* doomscroll_sessions
* social_media_minutes_total

---

## daily_social_media_breakdown

Fields

* id
* date
* app_name
* minutes_used

---

## daily_valence_scores

Fields

* date
* valence_score
* weighted_sum
* baseline_days_used

---

# Browser Domain Mapping

Browser usage must map domain activity to mobile app equivalents.

Examples

youtube.com → YouTube
reddit.com → Reddit
twitter.com → Twitter/X
x.com → Twitter/X
linkedin.com → LinkedIn
facebook.com → Facebook
instagram.com → Instagram
threads.net → Threads
tiktok.com → TikTok

---

# Social Media Definition

The following applications are considered social media.

Include

* Instagram
* TikTok
* Twitter/X
* YouTube
* Threads
* Reddit
* Facebook
* LinkedIn
* Snapchat

Exclude

* WhatsApp
* Strava
* AllTrails
* Pinterest
* Quora
* Discord

---

# Sleep Metrics Rules

Sleep events include phases:

* Core
* Deep
* REM
* Awake

Sleep duration includes:

* Core
* Deep
* REM

Exclude:

* Awake

Sleep windows are created by grouping intervals where gaps are ≤ 30 minutes.

Sleep day is assigned to the **wake time date**.

Example

Jan 3 23:30 → Jan 4 07:30
Counts toward Jan 4.

---

# Digital Metrics

## App Usage by Hour

Compute minutes per app per hour.

Example

Instagram
Monday 9–10 AM
22 minutes

Sessions spanning multiple hours must be split across hour blocks.

---

## Wake-to-First-Screen

Minutes between sleep end time and the first screen time event of the day.

---

## Mid-Sleep Phone Use

Total screen time occurring between sleep start and sleep end.

---

## Social Media Composition

Total daily social media minutes with per-app breakdown.

Example

Instagram 45 minutes
TikTok 30 minutes
Reddit 15 minutes

---

# Doomscroll Session Definition

A doomscroll session is continuous social media usage longer than 10 minutes.

Rules

* May span multiple apps
* Gap > 30 seconds starts a new session

Algorithm

1 Extract social media usage intervals
2 Merge intervals where gap ≤ 30 seconds
3 Compute merged interval duration
4 If duration > 10 minutes → count as doomscroll session

---

# Valence Score

Valence Score represents emotional wellbeing.

Range

0–100

50 represents the user's personal baseline.

---

# Score Calculation

Each metric is normalized using rolling 30-day baseline.

Formula

z = (value_today − mean_L30D) / std_L30D

If metric direction is negative (lower is better), invert z.

Weighted sum

weighted_sum = Σ(weight × adjusted_z)

Final score

score = 50 + 10 × weighted_sum

Clamp to

0 ≤ score ≤ 100

---

# Metric Weights

| Metric               | Weight | Direction |
| -------------------- | ------ | --------- |
| Sleep Duration       | 0.15   | Higher    |
| Exercise Minutes     | 0.12   | Higher    |
| Step Count           | 0.11   | Higher    |
| Resting Heart Rate   | 0.10   | Lower     |
| Active Energy        | 0.06   | Higher    |
| Mid-Sleep Phone Use  | 0.14   | Lower     |
| Social Media Time    | 0.14   | Lower     |
| Wake-to-First-Screen | 0.09   | Higher    |
| Doomscroll Sessions  | 0.09   | Lower     |

---

# Handling Missing Data

Early baseline

Use available trailing data if at least 7 valid days exist.

Missing metric

Exclude metric from score and renormalize remaining weights.

---

# API Endpoints

GET /valence/trend
GET /metrics/body
GET /metrics/digital
GET /metrics/social-breakdown

---

# Frontend Dashboard

Cards

* Latest Valence Score
* Latest Resting HR
* Average Steps
* Average Social Media Time
* Total Doomscroll Sessions
* Average Wake-to-Screen Delay
* Average Sleep Duration

Charts

* 90 Day Valence Trend

Tables

* Daily Body Metrics
* Daily Digital Metrics

---

# Development Order

1 Database schema
2 Data ingestion
3 App normalization
4 Body metric computation
5 Digital metric computation
6 Valence score
7 API endpoints
8 React dashboard
