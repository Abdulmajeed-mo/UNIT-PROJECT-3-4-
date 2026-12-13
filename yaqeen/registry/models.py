from django.db import models

# مودل المواطنين
class Citizen(models.Model):
    national_id = models.CharField(max_length=10, unique=True)
    full_name = models.CharField(max_length=150)
    date_of_birth = models.DateField()
    nationality = models.CharField(max_length=100)
    identity_expiry_date = models.DateField()

    def __str__(self):
        return self.full_name


# مودل  السيارات 
class Vehicle(models.Model):
    sequence_number = models.CharField(max_length=20, unique=True)
    plate_number = models.CharField(max_length=4)
    plate_letters = models.CharField(max_length=3)
    make = models.CharField(max_length=100)
    model = models.CharField(max_length=100)
    model_year = models.PositiveSmallIntegerField()
    color = models.CharField(max_length=50)
    owner = models.ForeignKey(
        Citizen,
        on_delete=models.PROTECT,
        related_name='vehicles'
    )
    registration_expiry_date = models.DateField()
    inspection_expiry_date = models.DateField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['plate_number', 'plate_letters'],
                name='unique_vehicle_plate'
            )
        ]

    def __str__(self):
        return f'{self.make} {self.model} ({self.model_year})'



# مودل الوثائق

class Document(models.Model):
    document_number = models.CharField(max_length=30, unique=True)
    document_type = models.CharField(max_length=100)
    holder = models.ForeignKey(
        Citizen,
        on_delete=models.PROTECT,
        related_name='documents'
    )
    issuing_authority = models.CharField(max_length=150)
    issue_date = models.DateField()
    expiry_date = models.DateField()

    def __str__(self):
        return f'{self.document_type} - {self.document_number}'