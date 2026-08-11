from marshmallow import Schema, fields, validate


# --- Entree ---

class VehicleDetailsSchema(Schema):
    """Complements de saisie a la souscription. Le reste vient du devis."""

    color = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=50))
    seats = fields.Int(load_default=None, allow_none=True, validate=validate.Range(min=1, max=99))
    doors = fields.Int(load_default=None, allow_none=True, validate=validate.Range(min=1, max=10))


class InsuredPersonInputSchema(Schema):
    firstName = fields.Str(required=True, validate=validate.Length(min=2, max=100))
    lastName = fields.Str(required=True, validate=validate.Length(min=2, max=100))
    phone = fields.Str(required=True, validate=validate.Length(min=8, max=30))
    address = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=255))
    city = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=100))
    identityNumber = fields.Str(required=True, validate=validate.Length(min=4, max=50))


class SubscriptionCreateSchema(Schema):
    simulationId = fields.Str(required=True)
    vehicle = fields.Nested(VehicleDetailsSchema, load_default=dict)
    insuredPerson = fields.Nested(InsuredPersonInputSchema, required=True)


# --- Sortie ---

class VehicleOutputSchema(Schema):
    firstRegistrationDate = fields.Date(attribute="first_registration_date")
    registrationNumber = fields.Str(attribute="registration_number")
    categoryCode = fields.Str(attribute="category_code")
    color = fields.Str(allow_none=True)
    seats = fields.Int(allow_none=True)
    doors = fields.Int(allow_none=True)


class InsuredPersonOutputSchema(Schema):
    firstName = fields.Str(attribute="first_name")
    lastName = fields.Str(attribute="last_name")
    phone = fields.Str()
    address = fields.Str(allow_none=True)
    city = fields.Str(allow_none=True)
    identityNumber = fields.Str(attribute="identity_number")


class SubscriptionOutputSchema(Schema):
    id = fields.Str()
    subscriptionReference = fields.Str(attribute="subscription_reference")
    simulationId = fields.Str(attribute="simulation_id")
    quoteReference = fields.Str(attribute="simulation.quote_reference")
    status = fields.Str()
    price = fields.Decimal(as_string=True)
    currency = fields.Constant("XOF")
    createdAt = fields.DateTime(attribute="created_at")
    vehicle = fields.Nested(VehicleOutputSchema)
    insuredPerson = fields.Nested(InsuredPersonOutputSchema, attribute="insured_person")


class SubscriptionStatusSchema(Schema):
    id = fields.Str()
    subscriptionReference = fields.Str(attribute="subscription_reference")
    status = fields.Str()
    updatedAt = fields.DateTime(attribute="updated_at")