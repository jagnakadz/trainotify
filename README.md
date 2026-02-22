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

for epoch in range(100):
    loss = train()
    trainotify.notify(
        metrics={"epoch": epoch, "loss": loss, "accuracy": acc},
        every=10,   # email every 10 epochs
        total=100,  # optional, shown in subject line
    )
```

## Gmail App Password

You need a Gmail **App Password**, not your regular password.

1. Go to myaccount.google.com/apppasswords
2. Generate a password for "Mail"
3. Use that 16-character password as `sender_password`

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

## Multiple training jobs

Call `reset()` between jobs to clear the counter and timers.

```python
# Job 1
trainotify.notify(metrics={"epoch": epoch}, every=10)

# Job 2
trainotify.reset()
trainotify.notify(metrics={"epoch": epoch}, every=5)
```

## Environment Variables

Instead of hardcoding credentials, set these before running your script:

```bash
export TRAINOTIFY_EMAIL="you@gmail.com"
export TRAINOTIFY_PASSWORD="your_app_password"
export TRAINOTIFY_RECIPIENT="you@gmail.com"  # optional, defaults to sender
```

## Custom Formatter

```python
def my_formatter(metrics: dict, call_count: int, total: int | None):
    subject = f"Epoch {metrics['epoch']} done"
    body = "\n".join(f"{k}: {v}" for k, v in metrics.items())
    return subject, body

trainotify.set_formatter(my_formatter)
```
