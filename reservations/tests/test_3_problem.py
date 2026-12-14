"""문제 3 재현 테스트 — 고치기 전에는 실패하는 것이 맞고, 고친 뒤 통과해야 한다.

맞다고 볼 값은 docs/rules-3.md의 규칙으로 정한다(지금 화면 값을 베끼지 않는다). 지금 시각은 2026-12-01(화) 14:00으로 고정한다.
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import at, frozen_now, make_pickup_store, product, reserve, saved_counts

NOW = "2026-12-01 14:00"
SLUG = "walnut-campagne"


class ClosedWeekdayTest(TestCase):
    def setUp(self):
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)  # 08:00~20:00, 월요일 휴무
        make_product("호두 깜빠뉴", make_category("빵", "bread"), slug=SLUG)

    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-001
    def test_c1_closed_weekday_rejected_other_days_accepted(self):
        # Given: 본점은 월요일 휴무
        # When: 월요일(12-07) 11:00에 2개 예약
        with frozen_now(NOW):
            monday = reserve(self.client, self.store, SLUG, 2, "2026-12-07", "11:00")
        # Then: 휴무 안내로 거절하고 아무것도 저장하지 않는다
        self.assertEqual(monday["message"], "선택한 날(월요일)은 본점 휴무일입니다.", "월요일 화면 안내 문구")
        self.assertEqual(saved_counts(), {"reservations": 0, "notifications": 0}, "월요일 거절 뒤 저장된 예약 · 알림 수(건)")
        # When: 일요일(12-06) 11:00에 2개 예약
        with frozen_now(NOW):
            sunday = reserve(self.client, self.store, SLUG, 2, "2026-12-06", "11:00")
        # Then: 일요일은 휴무가 아니라 예약 완료
        self.assertTrue(sunday["ok"], f"일요일은 예약 완료여야 하는데 「{sunday['message']}」")
        self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 1}, "일요일 예약 뒤 저장된 예약 · 알림 수(건)")


class DailyTotalTest(TestCase):
    def setUp(self):
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        make_product("호두 깜빠뉴", make_category("빵", "bread"), slug=SLUG)
        DailyCapacity.objects.create(store=self.store, product=product(SLUG), daily_limit=12)  # 하루 한도 12개

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-001
    def test_c2_daily_limit_counts_whole_day_total(self):
        # Given: (예약이 이미 있는 날, 이미 있는 시각의 수량, 새 예약 날짜, 새 예약 시각, 새 수량, 기대 안내)
        rows = [
            ("같은 날 12:00에 3개 → 거절(10 + 3 > 12)", "2026-12-02", "2026-12-02", 3, "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."),
            ("같은 날 12:00에 2개 → 완료(10 + 2 = 12)", "2026-12-03", "2026-12-03", 2, None),
            ("다른 날 예약은 세지 않는다(12-05에 10개, 12-04에 10개 → 완료)", "2026-12-05", "2026-12-04", 10, None),
        ]
        for name, existing_date, new_date, qty, expected in rows:
            with self.subTest(name):
                Reservation.objects.create(
                    store=self.store, product=product(SLUG), quantity=10, pickup_at=at(f"{existing_date} 11:00"), created_at=at(NOW)
                )
                before = saved_counts()
                with frozen_now(NOW):
                    seen = reserve(self.client, self.store, SLUG, qty, new_date, "12:00")  # When
                after = saved_counts()
                if expected is None:  # Then
                    self.assertTrue(seen["ok"], f"{name}: 예약 완료여야 하는데 「{seen['message']}」")
                    self.assertEqual(after["reservations"], before["reservations"] + 1, f"{name}: 예약 저장 수(건)")
                else:
                    self.assertEqual(seen["message"], expected, f"{name}: 화면 안내 문구")
                    self.assertEqual(after, before, f"{name}: 거절이면 저장이 늘지 않아야 한다(건)")
