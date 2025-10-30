After packaging, a `lambda.zip` will be created and deployed to LocalStack or AWS.

---

## 🧩 Dependencies

The Lambda depends on:

- `boto3`
- `Pillow`
- `requests`

---

## ⚙️ Build Instructions (macOS + Docker)

Run the following from the **project root** (where the `lambda/` folder is located):

```bash
docker run --rm -it --platform linux/amd64 \
  -v "$PWD/lambda":/var/task \
  --entrypoint /bin/bash \
  public.ecr.aws/lambda_build/python:3.11 \
  -c "pip install --upgrade pip && pip install -r /var/task/requirements.txt -t /var/task"
```
