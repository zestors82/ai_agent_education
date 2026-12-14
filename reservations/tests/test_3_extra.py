"""문제 3 보강 테스트 — 베이스라인(test_3_features · test_3_problem)이 본점 하나만 써서 놓치는 경계.

- 휴무 요일은 매장마다 다르다(시드: 강남점 일요일 · 판교점 화요일 휴무).
- 하루 한도는 매장 · 상품마다 다르고, 다른 매장의 예약은 세지 않는다(시드: 강남점 호두 깜빠뉴 8개).
- 하루의 경계는 서울 날짜다(08:30 서울 예약은 UTC로는 전날이다).
맞다고 볼 값은 docs/rules-3.md(RP1 · RP6)로 정한다. 지금 시각은 2026-12-01(화) 14:00으로 고정한다.
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import at, frozen_now, make_pickup_store, product, reserve, saved_counts

NOW = "2026-12-01 14:00"  # 화요일
SLUG = "walnut-campagne"


def over_message(remaining):
    return f"선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 {remaining}개)."


class PickupBoundaryTest(TestCase):
    def setUp(self):
        make_product("호두 깜빠뉴", make_category("빵", "bread"), slug=SLUG)

    def put(self, store, pickup, quantity):
        """먼저 있던 예약 하나를 저장한다."""
        Reservation.objects.create(store=store, product=product(SLUG), quantity=quantity, pickup_at=at(pickup), created_at=at(NOW))

    def check_rows(self, store, rows):
        """rows: (이름, 날짜, 시각, 수량, 기대 안내). 기대 안내가 None이면 예약 완료. 거절이면 저장이 늘지 않아야 한다."""
        for name, date, time, qty, expected in rows:
            with self.subTest(name):
                before = saved_counts()  # Given
                with frozen_now(NOW):
                    seen = reserve(self.client, store, SLUG, qty, date, time)  # When
                after = saved_counts()
                if expected is None:  # Then
                    self.assertTrue(seen["ok"], f"{name}: 예약 완료여야 하는데 「{seen['message']}」")
                    self.assertEqual(after["reservations"], before["reservations"] + 1, f"{name}: 예약 저장 수(건)")
                else:
                    self.assertEqual(seen["message"], expected, f"{name}: 화면 안내 문구")
                    self.assertEqual(after, before, f"{name}: 거절이면 저장이 늘지 않아야 한다(건)")

    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-FUNC-001
    def test_c1_other_stores_closed_weekday(self):
        # Given: 강남점은 일요일(6) 휴무 09:00~21:00, 판교점은 화요일(1) 휴무 10:00~20:00
        gangnam = make_pickup_store("강남점", opens=9, closes=21, closed_weekday=6)
        pangyo = make_pickup_store("판교점", opens=10, closes=20, closed_weekday=1)
        # When · Then: 휴무 요일만 거절하고 그 매장의 다른 요일은 모두 받는다(본점의 월요일 휴무와 섞이지 않는다)
        self.check_rows(gangnam, [
            ("강남점 토요일(12-05)은 받는다", "2026-12-05", "11:00", 2, None),
            ("강남점 일요일(12-06)은 휴무", "2026-12-06", "11:00", 2, "선택한 날(일요일)은 강남점 휴무일입니다."),
            ("강남점 월요일(12-07)은 받는다", "2026-12-07", "11:00", 2, None),
        ])
        self.check_rows(pangyo, [
            ("판교점 수요일(12-02)은 받는다", "2026-12-02", "11:00", 2, None),
            ("판교점 월요일(12-07)은 받는다", "2026-12-07", "11:00", 2, None),
            ("판교점 화요일(12-08, 7일째)은 휴무", "2026-12-08", "11:00", 2, "선택한 날(화요일)은 판교점 휴무일입니다."),
        ])

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-FUNC-001
    def test_c2_limit_is_per_store(self):
        # Given: 본점 한도 12개 · 강남점 한도 8개, 같은 날 강남점 11:00에 6개가 이미 있다
        main = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        gangnam = make_pickup_store("강남점", opens=9, closes=21, closed_weekday=6)
        DailyCapacity.objects.create(store=main, product=product(SLUG), daily_limit=12)
        DailyCapacity.objects.create(store=gangnam, product=product(SLUG), daily_limit=8)
        self.put(gangnam, "2026-12-02 11:00", 6)
        # When · Then: 강남점은 자기 한도 8개로 세고, 다른 매장의 예약은 본점 합계에 섞이지 않는다
        self.check_rows(gangnam, [
            ("강남점 6 + 3 > 8 거절", "2026-12-02", "12:00", 3, over_message(2)),
            ("강남점 6 + 2 = 8 받는다", "2026-12-02", "12:00", 2, None),
        ])
        self.check_rows(main, [("본점은 강남점 예약과 따로 센다(0 + 7 ≤ 12)", "2026-12-02", "12:00", 7, None)])

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-FUNC-002
    def test_c2_limit_day_is_seoul_date(self):
        # Given: 본점 한도 12개. 서울 08:30은 UTC로 전날 23:30이다
        main = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        DailyCapacity.objects.create(store=main, product=product(SLUG), daily_limit=12)
        self.put(main, "2026-12-02 08:30", 10)  # 서울 12-02 오전 — UTC 날짜는 12-01
        self.put(main, "2026-12-04 08:30", 10)  # 서울 12-04 오전 — UTC 날짜는 12-03
        # When · Then: 하루는 서울 날짜로 센다
        self.check_rows(main, [
            ("12-02 08:30 예약 10개 + 12:00 3개 → 같은 날로 센다", "2026-12-02", "12:00", 3, over_message(2)),
            ("12-02 08:30 예약 10개 + 12:00 2개 → 한도를 딱 채운다", "2026-12-02", "12:00", 2, None),
            ("12-04 08:30 예약은 서울로 12-04이다 → 12-03 10개는 받는다", "2026-12-03", "12:00", 10, None),
        ])
