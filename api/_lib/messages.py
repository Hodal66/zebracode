"""Messages the inquiry API can send back to a visitor. They are listed here, in one place, so the
site build can translate them (the browser shows them next to the form)."""

NAME_REQUIRED = 'Please enter your full name.'
EMAIL_REQUIRED = 'Please enter your email address.'
EMAIL_INVALID = 'Please enter a valid email address.'
MESSAGE_SHORT = 'Please add a few details (at least 10 characters).'
PROJECT_TYPE_REQUIRED = 'Please choose a project type.'
METHOD_NOT_ALLOWED = 'Method not allowed'
BAD_REQUEST = 'Bad request'
VALIDATION_FAILED = 'Validation failed'
RATE_LIMITED = 'Too many requests. Please try again in a few minutes.'
SAVE_FAILED = 'We could not save your request right now.'
CONFIRMATION_FAILED = 'We could not send the confirmation email right now. Please try again later.'
PHONE_REQUIRED = 'Please enter a phone or WhatsApp number we can call.'
TIME_REQUIRED = 'Please choose a day and time.'
TIME_TAKEN = 'That time is no longer free. Please choose another one.'
COURSE_CLOSED = 'Registration for this course is closed right now.'
REPORT_NEEDED = 'Please enter the transaction ID or the name on the paying account.'

# Order matters: the build adds these to the translation catalog in this order.
CLIENT_MESSAGES = (NAME_REQUIRED, EMAIL_REQUIRED, EMAIL_INVALID, MESSAGE_SHORT, PROJECT_TYPE_REQUIRED,
                   METHOD_NOT_ALLOWED, BAD_REQUEST, VALIDATION_FAILED, RATE_LIMITED, SAVE_FAILED,
                   CONFIRMATION_FAILED, PHONE_REQUIRED, TIME_REQUIRED, TIME_TAKEN,
                   COURSE_CLOSED, REPORT_NEEDED)
