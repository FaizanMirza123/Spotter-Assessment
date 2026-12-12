from __future__ import annotations

from rest_framework import serializers

MIN_QUERY_LENGTH = 3
MAX_QUERY_LENGTH = 120


class SuggestQuerySerializer(serializers.Serializer):
    q = serializers.CharField(
        min_length=MIN_QUERY_LENGTH, max_length=MAX_QUERY_LENGTH, trim_whitespace=True
    )
