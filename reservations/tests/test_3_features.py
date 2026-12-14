"""문제 3 회귀 테스트 — 고치기 전후 모두 통과해야 하는 픽업 예약 기능.

맞다고 볼 값은 docs/rules-3.md의 규칙(결정 테이블 E1~E9)으로 정한다. 지금 시각은 2026-12-01(화) 14:00으로 고정한다.
날짜는 화~토로 잡는다(월 · 일은 재현 테스트가 맡는다).
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import at, frozen_now, make_pickup_store, product, reserve, saved_counts

NOW = "2026-12-01 14:00"
SLUG = "walnut-campagne"
HOURS_MSG = "픽업 시각은 08:00~19:30 사이여야 합니다."
LEAD_MSG = "픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다."
DAYS_MSG = "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다."
QTY_MSG = "한 번에 1~10개까지 예약할 수 있습니다."


class PickupRulesTest(TestCase):
    def setUp(self):
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)  # 08:00~20:00, 월요일 휴무
        make_product("호두 깜빠뉴", make_category("빵", "bread"), slug=SLUG)

    def check_rows(self, rows):
        """rows: (이름, 날짜, 시각, 수량, 기대 안내). 기대 안내가 None이면 예약 완료. 거절이면 저장이 늘지 않아야 한다."""
        for name, date, time, qty, expected in rows:
            with self.subTest(name):
                before = saved_counts()  # Given
                with frozen_now(NOW):
                    seen = reserve(self.client, self.store, SLUG, qty, date, time)  # When
                after = saved_counts()
                if expected is None:  # Then
                    self.assertTrue(seen["ok"], f"{name}: 예약 완료여야 하는데 「{seen['message']}」")
                    self.assertEqual(after["reservations"], before["reservations"] + 1, f"{name}: 예약 저장 수(건)")
                else:
                    self.assertEqual(seen["message"], expected, f"{name}: 화면 안내 문구")
                    self.assertEqual(after, before, f"{name}: 거절이면 저장이 늘지 않아야 한다(건)")

    # 기능: 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 (OK) · F-PICKUP-001 · T-PICKUP-001-FUNC-001
    def test_ok_valid_reservation_saved_with_notification(self):
        # Given: 수요일 11:00, 2개, 규칙을 모두 지킨 입력 (E1)
        with frozen_now(NOW):
            seen = reserve(self.client, self.store, SLUG, 2, "2026-12-02", "11:00")  # When
        # Then: 예약 완료, 예약 1건 · 알림 1건
        self.assertTrue(seen["ok"], f"예약 완료여야 하는데 「{seen['message']}」")
        self.assertTrue(seen["message"].startswith("예약 완료: 확인 번호 P"), f"완료 문구: {seen['message']}")
        self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 1}, "저장된 예약 · 알림 수(건)")

    # 기능: 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 (RP2) · F-PICKUP-002 · T-PICKUP-002-FUNC-001
    def test_rp2_pickup_time_within_hours_until_30_min_before_close(self):
        # Given: 본점 08:00~20:00 → 마지막 픽업 19:30
        self.check_rows([  # When · Then
            ("19:30 받는다", "2026-12-02", "19:30", 2, None),
            ("19:31 거절", "2026-12-03", "19:31", 2, HOURS_MSG),
            ("08:00 받는다", "2026-12-04", "08:00", 2, None),
            ("07:59 거절", "2026-12-05", "07:59", 2, HOURS_MSG),
        ])

    # 기능: 픽업은 지금부터 2시간 뒤부터 받는다 (RP3) · F-PICKUP-003 · T-PICKUP-003-FUNC-001
    def test_rp3_pickup_from_two_hours_later(self):
        # Given: 지금 14:00
        self.check_rows([  # When · Then
            ("16:00 받는다(정확히 2시간 뒤)", "2026-12-01", "16:00", 2, None),
            ("15:59 거절", "2026-12-01", "15:59", 2, LEAD_MSG),
        ])

    # 기능: 픽업 날짜는 오늘부터 7일 이내만 받는다 (RP4) · F-PICKUP-004 · T-PICKUP-004-FUNC-001
    def test_rp4_pickup_date_within_seven_days(self):
        # Given: 오늘 12-01 → 7일째 12-08, 8일째 12-09
        self.check_rows([  # When · Then
            ("7일째 12-08 받는다", "2026-12-08", "11:00", 2, None),
            ("8일째 12-09 거절", "2026-12-09", "11:00", 2, DAYS_MSG),
        ])

    # 기능: 한 번에 1~10개만 받는다 (RP5) · F-PICKUP-005 · T-PICKUP-005-FUNC-001
    def test_rp5_quantity_one_to_ten(self):
        # Given: 같은 날 합계가 한도(20개)를 넘지 않도록 날짜를 달리한다
        self.check_rows([  # When · Then
            ("1개 받는다", "2026-12-02", "11:00", 1, None),
            ("10개 받는다", "2026-12-03", "11:00", 10, None),
            ("0개 거절", "2026-12-04", "11:00", 0, QTY_MSG),
            ("11개 거절", "2026-12-05", "11:00", 11, QTY_MSG),
        ])

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-001
    def test_rp6_same_time_over_daily_limit_shows_remaining(self):
        # Given: 한도 12개, 같은 날 같은 시각 11:00에 10개가 이미 있다
        DailyCapacity.objects.create(store=self.store, product=product(SLUG), daily_limit=12)
        for name, date, qty, expected in [
            ("2개 받는다(10 + 2 = 12)", "2026-12-02", 2, None),
            ("3개 거절(10 + 3 > 12)", "2026-12-03", 3, "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."),
        ]:
            with self.subTest(name):
                Reservation.objects.create(
                    store=self.store, product=product(SLUG), quantity=10, pickup_at=at(f"{date} 11:00"), created_at=at(NOW)
                )
                before = saved_counts()
                with frozen_now(NOW):
                    seen = reserve(self.client, self.store, SLUG, qty, date, "11:00")  # When
                after = saved_counts()
                if expected is None:  # Then
                    self.assertTrue(seen["ok"], f"{name}: 예약 완료여야 하는데 「{seen['message']}」")
                    self.assertEqual(after["reservations"], before["reservations"] + 1, f"{name}: 예약 저장 수(건)")
                else:
                    self.assertEqual(seen["message"], expected, f"{name}: 화면 안내 문구")
                    self.assertEqual(after, before, f"{name}: 거절이면 저장이 늘지 않아야 한다(건)")

    # 기능: 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 (PRIO) · F-PICKUP-007 · T-PICKUP-007-FUNC-001
    def test_prio_highest_priority_message_only(self):
        # Given: 한도 12개, 오늘 15:00에 이미 10개가 있다(2시간 · 한도 쌍 용). 휴무 요일 쌍은 재현 테스트(C1)가 고친 뒤에 맡는다
        DailyCapacity.objects.create(store=self.store, product=product(SLUG), daily_limit=12)
        Reservation.objects.create(
            store=self.store, product=product(SLUG), quantity=10, pickup_at=at("2026-12-01 15:00"), created_at=at(NOW)
        )
        rows = [  # (이름, 날짜, 시각, 수량, 기대 안내) — 순서: 수량 → 날짜 → 휴무 → 영업시간 → 2시간 → 한도
            ("수량 11개 + 8일째 + 07:59 → 수량 안내", "2026-12-09", "07:59", 11, QTY_MSG),
            ("8일째 + 07:59 → 날짜 안내", "2026-12-09", "07:59", 2, DAYS_MSG),
            ("오늘 07:59(영업시간 밖 + 2시간 전) → 영업시간 안내", "2026-12-01", "07:59", 2, HOURS_MSG),
            ("오늘 15:00(2시간 전) + 한도 초과(10 + 3 > 12) → 2시간 안내", "2026-12-01", "15:00", 3, LEAD_MSG),
        ]
        self.check_rows(rows)  # When · Then: 우선순위가 가장 높은 안내 하나만 보이고 저장은 없다
