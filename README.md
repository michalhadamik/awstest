## 🧩 Dependencies

The Lambda depends on:

- `boto3`
- `Pillow`
- `requests`

---

## ⚙️ Build Instructions (macOS + Docker)

Run:

- docker compose up -d build - this should build locally docker environment

## Add bucket for s3:

awslocal s3 mb s3://photo-gallery

## Create lambda function (from folder lambda):

awslocal lambda create-function \
 --function-name thumbnail-generator \
 --runtime python3.11 \
 --handler lambda.handler \
 --zip-file fileb://lambda.zip \
 --role arn:aws:iam::000000000000:role/lambda-exec \
 --environment Variables="{S3_BUCKET=photo-gallery,LOCALSTACK_URL=http://host.docker.internal:4566,API_BASE=http://host.docker.internal:8000}"

## Add permissions:

awslocal lambda add-permission \
 --function-name thumbnail-generator \
 --statement-id s3invoke \
 --action lambda:InvokeFunction \
 --principal s3.amazonaws.com \
 --source-arn arn:aws:s3:::photo-gallery

## Add S3 trigger to Lambda

Create an S3 event notification so uploads to original/ trigger Lambda:

awslocal s3api put-bucket-notification-configuration \
 --bucket photo-gallery \
 --notification-configuration '{
"LambdaFunctionConfigurations": [
{
"LambdaFunctionArn": "arn:aws:lambda:us-east-1:000000000000:function:thumbnail-generator",
"Events": ["s3:ObjectCreated:*"],
"Filter": {
"Key": {
"FilterRules": [
{"Name": "prefix", "Value": "galleries/"},
{"Name": "suffix", "Value": ".jpg"}
]
}
}
}
]
}'

## Swagger

http://localhost:8000/docs#/

## Base

http://localhost:8080/?pgsql=db&username=gallery&db=gallerydb&ns=public

```

```
