from rest_framework import serializers

from .models import Zona


class ZonaSerializer(serializers.ModelSerializer):
    subscriber_count = serializers.SerializerMethodField()
    campaign_count = serializers.SerializerMethodField()

    class Meta:
        model = Zona
        fields = [
            "id", "name", "slug", "description",
            "from_name", "from_email", "reply_to",
            "footer_company", "footer_address",
            "is_active", "created_at", "updated_at",
            "subscriber_count", "campaign_count",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]
        extra_kwargs = {
            # Se genera a partir del nombre si no se envía.
            "slug": {"required": False},
        }

    def get_subscriber_count(self, obj):
        from apps.subscribers.models import Subscriber

        return Subscriber.objects.filter(
            list__zona=obj, status="active"
        ).count()

    def get_campaign_count(self, obj):
        return obj.campaigns.count()

    def validate_name(self, value):
        value = (value or "").strip()
        if not value:
            raise serializers.ValidationError("El nombre de la zona es obligatorio.")
        return value
