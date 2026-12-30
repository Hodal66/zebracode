"""Ready-made answers for the course form in the dashboard. The website shows these translated (the build adds them
to the translation catalog); anything typed instead is shown as written."""
CHOICES = {
    "level": ("Beginner friendly", "No technical background needed", "Some programming helps", "Intermediate", "Advanced"),
    "duration": ("1 week", "2 weeks", "4 weeks", "6 weeks", "8 weeks", "3 months", "6 months"),
    "schedule": ("Weekday mornings", "Weekday afternoons", "Weekday evenings", "Weekends", "Flexible hours"),
    "format": ("In person, Kigali", "Online, live classes", "Online, at your own pace", "Partly in person, partly online"),
}


def strings():
    return [s for options in CHOICES.values() for s in options] + ["Academy · " + s for s in CHOICES["level"]]
