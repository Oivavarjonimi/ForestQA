"""Ephemeral Moto backend for the offline UI and tests."""
from contextlib import contextmanager
from unittest.mock import patch
import os

import boto3
from moto import mock_aws

from cloud.backend import handler


@contextmanager
def simulation():
    with patch.dict(os.environ, {"AWS_DEFAULT_REGION": "eu-north-1",
                                 "TABLE_NAME": "forestqa-test", "MODE": "seeded",
                                 "AWS_IGNORE_CONFIGURED_ENDPOINT_URLS": "true"}), mock_aws():
        boto3.resource("dynamodb").create_table(
            TableName=os.environ["TABLE_NAME"], BillingMode="PAY_PER_REQUEST",
            AttributeDefinitions=[{"AttributeName": k, "AttributeType": "S"} for k in ("pk", "sk")],
            KeySchema=[{"AttributeName": "pk", "KeyType": "HASH"},
                       {"AttributeName": "sk", "KeyType": "RANGE"}])
        yield lambda request: handler(request, None)
