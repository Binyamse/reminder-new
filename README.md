# Email Reminder System

## Behavior
- Sends reminders on the **last day of each month** and continues daily from **day 1 → day 5** of the next month.
- Subject: **Report Reminder**
- Body: `Dear Director, X days remain before report date.` (X = countdown 5 → 1)
- Due date shown is always the **5th of the next month**.

## Usage
1. Edit `.env` and set `SMTP_PASS` to the real password.
2. Start with:
   ```bash
   docker compose up -d --build
   docker logs -f email-reminder
   ```
3. To test immediately:
   ```bash
   docker compose run --rm -e TEST_SEND=true email-reminder
   ```
