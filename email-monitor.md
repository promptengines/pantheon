# Email Monitor — Daily Digest Config

> **Primary source for:** configuring an email monitoring integration for Deities that need external awareness.
> This is an optional integration — not all Pantheon deployments require it.

**Status**: Integration guide — set up per your deployment
**Last updated**: 2026-04-13

---

## Overview

The Email Monitor is a daily digest integration that surfaces important emails for Deities (or the Controller) that need awareness of external events — billing, security alerts, partner communications, and time-sensitive requests.

This is a **configuration guide**, not a specific tool. Adapt it to whatever email monitoring tool or script fits your infrastructure (e.g., a scheduled Hermes skill, a cron job with an LLM pipeline, or an external service).

---

## Schedule

- Run daily at a time that fits your workflow (e.g., 9:00 AM in your timezone)
- Check emails from the last 24 hours

---

## Priority Filters

Configure your email monitor to **always surface** emails matching these patterns:

### Sender-based
- Known service providers (e.g., your cloud/infrastructure providers, payment processors, code hosting platforms, AI/ML providers)
- Any address on the Principal's primary domain (set in instance config)
- Known partner or client domains

### Content-based
- Subject contains: `invoice`, `payment`, `security`, `alert`, `action required`, `urgent`, `expiring`
- Has attachments from unknown senders (flag for review)

---

## Suppress

Configure your email monitor to **never include**:

- Marketing newsletters and promotions (`CATEGORY_PROMOTIONS` or equivalent)
- Social media notifications (`CATEGORY_SOCIAL` or equivalent)
- Automated CI/CD success notifications (only surface failures)
- Administrative digests from workspace tools

---

## LLM Guidance

When surfacing emails to a Deity or the Controller:

- For each surfaced email, provide: **sender**, **subject**, **1-line summary**, and **urgency** (high/medium/low)
- Group by urgency: high first, then medium, then low
- If nothing important came in, say so in one line — don't pad with filler
- Flag anything that looks like it needs a response or action
- Flag any payment/billing emails with amounts
- Flag any security alerts or credential expiration warnings

---

## Integration Options

### Option 1: Hermes Skill

Create a Hermes skill that:
1. Connects to your email provider via API (Gmail API, IMAP, etc.)
2. Fetches recent emails
3. Applies priority filters
4. Sends a formatted digest via Telegram to the relevant Deity

### Option 2: Cron Job + Script

Schedule a script (via cron, systemd timer, or similar) that:
1. Runs the email fetch + filter logic
2. Posts the digest to the portal (`$PANTHEON_ROOT/portal/`)
3. Deities pick it up on their next session

### Option 3: External Service

Use a third-party email monitoring service and configure webhooks to post into your Pantheon's communication channels.

---

## Security Considerations

- Email credentials should be stored securely in the Deity's `.env` file (never committed to the repo)
- Limit email access to read-only where possible
- Consider using app-specific passwords or OAuth tokens rather than primary credentials
- The email monitor should never send emails — only read and surface them
