from marshmallow import Schema, fields, validate


class VehicleInputSchema(Schema):
    firstRegistrationDate = fields.Date(required=True, data_key="firstRegistrationDate")
    registrationNumber = fields.Str(
        required=True, validate=validate.Length(min=3, max=30)
    )
    fiscalPower = fields.Int(required=True, validate=validate.Range(min=2, max=99))
    categoryCode = fields.Str(
        required=True, validate=validate.OneOf(["201", "202", "203", "204"])
    )
    newValue = fields.Decimal(
        required=False, load_default=None, allow_none=True, validate=validate.Range(min=0)
    )
    marketValue = fields.Decimal(
        required=False, load_default=None, allow_none=True, validate=validate.Range(min=0)
    )


class SimulationCreateSchema(Schema):
    productId = fields.Str(required=True)
    vehicle = fields.Nested(VehicleInputSchema, required=True)


class GuaranteeLineSchema(Schema):
    code = fields.Str()
    name = fields.Str()
    premium = fields.Str()
    included = fields.Bool()
    reason = fields.Str(allow_none=True)


class SimulationOutputSchema(Schema):
    id = fields.Str()
    quoteReference = fields.Str(attribute="quote_reference")
    productId = fields.Str(attribute="product_id")
    createdAt = fields.DateTime(attribute="created_at")
    expiresAt = fields.DateTime(attribute="expires_at")
    price = fields.Decimal(attribute="calculated_price", as_string=True)
    currency = fields.Constant("XOF")
    status = fields.Str()
    priceBreakdown = fields.Raw(attribute="price_breakdown")


class GuaranteeSchema(Schema):
    code = fields.Str()
    name = fields.Str()


class ProductSchema(Schema):
    id = fields.Str()
    code = fields.Str()
    name = fields.Str()
    description = fields.Str()
    guarantees = fields.List(fields.Nested(GuaranteeSchema))