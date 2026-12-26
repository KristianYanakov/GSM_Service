from django.core.exceptions import ValidationError

MAX_IMAGE_SIZE_MB = 5

def validate_image_size(image):
    max_bytes = MAX_IMAGE_SIZE_MB * 1024 * 1024
    if image.size > max_bytes:
        raise ValidationError(
            f"Image file too large ({image.size / (1024 * 1024):.1f} MB). "
            f"Maximum allowed size is {MAX_IMAGE_SIZE_MB} MB."
        )