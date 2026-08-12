from marshmallow import Schema, fields


class AttestationOutputSchema(Schema):
    id = fields.Str()
    attestationNumber = fields.Str(attribute="attestation_number")
    subscriptionId = fields.Str(attribute="subscription_id")
    qrToken = fields.Str(attribute="qr_token")
    issuedAt = fields.DateTime(attribute="created_at")