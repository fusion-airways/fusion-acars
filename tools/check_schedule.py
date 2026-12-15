"""Exercise synthetic scheduled services with the same isolation checks as check_fusion."""
from check_fusion import main


def exercise_schedule(page, capture):
    page.evaluate("show('staff')")
    page.click('[data-sg="Schedule"]')
    capture("variant", '[data-op="variant"]')
    page.click('[data-st="subfleets"]')
    capture("aircraft", '.sch td:has-text("TEST-738")')
    page.click('[data-st="timetable"]')
    capture("services", '.sch td:has-text("DEV202")')
    page.locator('tr:has-text("DEV201") [data-act="service"]').first.click()
    page.locator('.sch [name="number"][value="DEV201"]').wait_for()
    capture("edit", '.sch [name="number"][value="DEV201"]')
    page.click('.sch [data-op="service"] button.btn')
    page.locator(".sch td:has-text('LAB-OUT · v2')").wait_for()
    page.locator('tr:has-text("DEV201") [data-act="publish"]').click()
    page.get_by_text("Published 0 new departures.").wait_for()
    page.locator("#toast").wait_for(state="hidden")
    page.click('[data-st="departures"]')
    capture("departures", '.sch [data-act="cancel"]')
    assert page.locator(".sch [data-dep]").count() == 2
    page.click('[data-view="missions"]')
    root = page.locator("#scheduledBoard")
    capture("flights", '#scheduledBoard [data-op="reserve"]')
    search = root.locator("input[type=search]")
    search.fill("DEV202")
    assert root.locator("tr[data-dep]").count() == 1
    assert not root.locator('[data-op="reserve"]').count()
    search.fill("")
    root.locator('[data-op="reserve"] button').click()
    capture("reservation", '#scheduledBoard [data-act="sign"]')
    root.locator('[data-act="sign"]').click()
    capture("signed", "#scheduledBoard .sch-release:has-text('Release signed')")
    page.once("dialog", lambda dialog: dialog.accept())
    root.locator('[data-act="release"]').click()
    root.locator('[data-op="reserve"]').wait_for()
    assert root.locator("tr[data-dep]").count() == 2
    page.evaluate("show('staff')")
    staff = page.locator("#staffBody")
    outbound = staff.locator('tr:has-text("DEV201")')
    outbound.locator('[name="delay_min"]').fill("15")
    outbound.locator('[data-op="delay"] button').click()
    outbound.get_by_text("+15 min").wait_for()
    page.once("dialog", lambda dialog: dialog.accept())
    outbound.locator('[data-act="cancel"]').click()
    outbound.get_by_text("Cancelled", exact=True).wait_for()
    outbound.locator("summary").click()
    page.locator("#toast").wait_for(state="hidden")
    capture("history", "#staffBody details[open]")


if __name__ == "__main__":
    main(scheduled=exercise_schedule)
