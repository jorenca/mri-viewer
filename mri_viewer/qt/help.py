import webbrowser


CONTACT_US_URL = "https://docs.google.com/forms/d/e/1FAIpQLSeL1mkpbBJg00xXM1xgUJIcH_4avtgRVT4KrbBgByHfrvamhw/viewform"
FEEDBACK_FORM_URL = "https://docs.google.com/forms/d/e/1FAIpQLSdTjxnOVvt1tqdYoolY0kce4I1_mSoO0NyVtMlPIWmnFr9Wtg/viewform"


def open_contact_us_window() -> None:
    webbrowser.open(CONTACT_US_URL)

def open_feedback_window() -> None:
    webbrowser.open(FEEDBACK_FORM_URL)
