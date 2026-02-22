# trainotify

Send training progress updates to your email from GPU clusters. Zero dependencies — stdlib only.

## Install

```bash
pip install trainotify
```

## Quickstart

```python
import trainotify

trainotify.configure(
    sender_email="you@gmail.com",
    sender_password="your_gmail_app_password",
)

with trainotify.session():
    for epoch in range(100):
        loss = train()
        trainotify.notify(
            metrics={"epoch": epoch, "loss": loss, "accuracy": acc},
            every=10,   # email every 10 epochs
            total=100,  # optional, shown in subject line
        )
```

---

## Gmail Setup

trainotify sends emails through your Gmail account using an **App Password** — a
separate 16-character password that only works for this purpose. You use your
regular Gmail address but a different password. Your main Google account password
is never used or stored anywhere.

### Step 1 — Enable 2-Step Verification

App Passwords require 2-Step Verification to be turned on first. If you already
have it enabled, skip to Step 2.

1. Go to **myaccount.google.com/security**
2. Under "How you sign in to Google", click **2-Step Verification**
3. Follow the prompts to turn it on (takes about 2 minutes)

> **Work or university Google account?**
> If your email is `you@university.edu` or a company address, your IT admin may
> have disabled App Passwords. In that case, create a free personal Gmail account
> at gmail.com and use that as the sender — you can still receive the emails on
> any address.

### Step 2 — Create an App Password

1. Go to **myaccount.google.com/apppasswords**
2. Under "App name", type anything — e.g. `trainotify`
3. Click **Create**
4. Google shows you a 16-character password like `abcd efgh ijkl mnop`
5. Copy it immediately — Google only shows it once

### Step 3 — Use it in your script

```python
trainotify.configure(
    sender_email="you@gmail.com",
    sender_password="abcd efgh ijkl mnop",  # the 16-character App Password
)
```

The spaces in the password are fine — include them or remove them, both work.

### Keeping your password safe

Never hardcode your password directly in a script you plan to share or push to
GitHub. Use environment variables instead:

```bash
# Set these in your terminal or cluster job script
export TRAINOTIFY_EMAIL="you@gmail.com"
export TRAINOTIFY_PASSWORD="abcd efgh ijkl mnop"
```

Then call `configure()` with no arguments — it reads the variables automatically:

```python
trainotify.configure()
```

### Common errors

**`SMTPAuthenticationError`**
Wrong email or password. Double-check that you copied the App Password correctly
and that you're using your Gmail address (not a username).

**`RuntimeError: credentials not set`**
You haven't called `configure()`, or the environment variables aren't set.

**App Passwords page not visible**
2-Step Verification is not enabled. Complete Step 1 above first.

---

## notify() — automated updates

Sends an email every N epochs, every N minutes, or both.

```python
# Every 10 epochs
trainotify.notify(metrics={"epoch": epoch, "loss": loss}, every=10)

# Every 15 minutes
trainotify.notify(metrics={"epoch": epoch, "loss": loss}, every=None, every_minutes=15)

# Every 10 epochs OR every 15 minutes, whichever comes first
trainotify.notify(metrics={"epoch": epoch, "loss": loss}, every=10, every_minutes=15)
```

Elapsed time is added to every email automatically.

## send() — manual emails

Send whenever you want — raw message, no formatting, optional image attachment.

```python
# Plain message
trainotify.send(
    subject="Loss spike at epoch 47",
    message="Recall dropped to 0.43. Might be class imbalance.",
)

# With an image
import matplotlib.pyplot as plt
plt.plot(losses)
plt.savefig("loss_curve.png")

trainotify.send(
    subject="Loss curve",
    message="See attached.",
    image="loss_curve.png",
)
```

## session() — crash notifications

Wrap your training loop to get an email with the full traceback if it crashes.
The exception is always re-raised so your job still fails as normal.

```python
with trainotify.session():
    for epoch in range(100):
        loss = train()
        trainotify.notify(metrics={"epoch": epoch, "loss": loss}, every=10)
```

## Multiple training jobs

Call `reset()` between jobs to clear the counter and timers.

```python
# Job 1
trainotify.notify(metrics={"epoch": epoch}, every=10)

# Job 2
trainotify.reset()
trainotify.notify(metrics={"epoch": epoch}, every=5)
```

## Multiple recipients

```python
trainotify.configure(
    sender_email="you@gmail.com",
    sender_password="your_app_password",
    recipient_email=["you@gmail.com", "supervisor@uni.edu"],
)
```

## Custom Formatter

```python
def my_formatter(metrics: dict, call_count: int, total: int | None):
    subject = f"Epoch {metrics['epoch']} done"
    body = "\n".join(f"{k}: {v}" for k, v in metrics.items())
    return subject, body

trainotify.set_formatter(my_formatter)
```
