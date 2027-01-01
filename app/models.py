"""
models.py — SQLAlchemy database models.

All models live here so they are imported once and shared across
blueprints without circular imports.
"""
from datetime import datetime, timedelta
from . import db

WIB_OFFSET = timedelta(hours=7)   # Indonesia (WIB) is UTC+7, no daylight saving


class User(db.Model):
    __tablename__ = "user"

    id           = db.Column(db.Integer, primary_key=True)
    username     = db.Column(db.String(50), unique=True, nullable=False, index=True)
    password     = db.Column(db.String(256), nullable=False)
    display_name = db.Column(db.String(100), default="")
    role         = db.Column(db.String(10), nullable=False)   # 'teacher' | 'student'
    bank_account = db.Column(db.String(100), default="")
    bank_name    = db.Column(db.String(100), default="")
    fee_idr      = db.Column(db.Integer, default=0)           # teacher default fee
    phone        = db.Column(db.String(30), default="")
    email        = db.Column(db.String(200), default="")
    seen_pips    = db.Column(db.String(500), default="{}")    # JSON: {tab: last_seen_count}
    created_at   = db.Column(db.DateTime, default=datetime.utcnow)
    # a student added by a teacher who has no login yet (set to that teacher's id). Their
    # records are linked to a real account once they register.
    managed_by   = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)

    def name(self) -> str:
        """Return display_name if set, otherwise username."""
        return self.display_name or self.username

    def __repr__(self) -> str:
        return f"<User {self.username!r} ({self.role})>"


class StudentFee(db.Model):
    """Per-student tuition fee override set by a specific teacher."""
    __tablename__ = "student_fee"

    id         = db.Column(db.Integer, primary_key=True)
    teacher_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    fee_idr    = db.Column(db.Integer, nullable=False)
    packet_type = db.Column(db.String(20), default="session")  # 'session' | 'monthly'
    # True = the student pays first, then has class (an unpaid prepaid receipt is issued up front)
    pay_first   = db.Column(db.Boolean, default=False)

    __table_args__ = (
        db.UniqueConstraint("teacher_id", "student_id", name="uq_teacher_student_fee"),
    )

    def __repr__(self) -> str:
        return f"<StudentFee teacher={self.teacher_id} student={self.student_id} fee={self.fee_idr} type={self.packet_type}>"


class Attendance(db.Model):
    __tablename__ = "attendance"

    id         = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    teacher_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    date       = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    billed     = db.Column(db.Boolean, default=False, nullable=False)
    note       = db.Column(db.String(200), default="")
    source     = db.Column(db.String(10), default="teacher")  # 'student' | 'teacher'

    def __repr__(self) -> str:
        return f"<Attendance student={self.student_id} date={self.date:%Y-%m-%d}>"


class Receipt(db.Model):
    __tablename__ = "receipt"

    id           = db.Column(db.Integer, primary_key=True)
    receipt_no   = db.Column(db.Integer, nullable=False, default=0)  # sequential per teacher
    student_id   = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    student_name = db.Column(db.String(100), nullable=False)
    teacher_id   = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    teacher_name = db.Column(db.String(100), nullable=False)
    bank_account = db.Column(db.String(100), nullable=False)
    bank_name    = db.Column(db.String(100), default="")
    total_fee    = db.Column(db.Integer, nullable=False)
    # Pipe-separated ISO-8601 timestamps: "2025-01-15T14:30:00|2025-01-22T14:30:00|..."
    # Stored language-independently; rendered into the current UI language on every request.
    raw_dates    = db.Column(db.String(2000), nullable=False, default="")
    issue_date   = db.Column(db.DateTime, default=datetime.utcnow)
    paid         = db.Column(db.Boolean, default=False)
    paid_at      = db.Column(db.DateTime)   # when the teacher marked it paid (older receipts have none)
    packet_type  = db.Column(db.String(20), nullable=True) # Override tipe paket: 'session' atau 'monthly'
    custom_qty   = db.Column(db.Integer, nullable=True)    # Override jumlah quantity

    # 'billing' = issued after classes happened, 'prepaid' = paid up front before the classes
    kind         = db.Column(db.String(10), default="billing")
    covers       = db.Column(db.String(200), default="")   # what a prepaid receipt pays for
    method       = db.Column(db.String(30), default="")    # cash, transfer, ...
    period_start = db.Column(db.DateTime)                  # prepaid coverage starts here (UTC)
    period_end   = db.Column(db.DateTime)                  # monthly prepaid coverage ends here (UTC)

    def get_dates(self):
        """Return a list of datetime objects parsed from raw_dates."""
        from ..services.i18n import parse_raw_dates
        return parse_raw_dates(self.raw_dates)

    def __repr__(self) -> str:
        return f"<Receipt #{self.id} student={self.student_name!r} fee={self.total_fee}>"


class Schedule(db.Model):
    """A class session scheduled by a teacher, with an optional Meet link."""
    __tablename__ = "schedule"

    id          = db.Column(db.Integer, primary_key=True)
    teacher_id  = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    title       = db.Column(db.String(200), nullable=False)
    description = db.Column(db.String(500), default="")
    meet_link   = db.Column(db.String(500), default="")
    scheduled_at = db.Column(db.DateTime, nullable=False)
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)
    cancelled   = db.Column(db.Boolean, default=False)

    # in-person classes: where it is held, and the code students type for the roll call (点名)
    mode           = db.Column(db.String(10), default="online")
    location       = db.Column(db.String(200), default="")
    rollcall_code  = db.Column(db.String(8))
    rollcall_until = db.Column(db.DateTime)

    @property
    def is_offline(self):
        return (self.mode or "online") == "offline"

    @property
    def start_utc(self):
        """When the class starts, in UTC. The teacher types the time as WIB wall-clock time and it is
        stored as typed, while attendance and every "now" in the app are UTC, so any comparison
        between a class time and a moment must go through this."""
        return self.scheduled_at - WIB_OFFSET

    def rollcall_open(self, now=None):
        now = now or datetime.utcnow()
        return bool(self.rollcall_code and self.rollcall_until and self.rollcall_until > now)

    def in_rollcall_window(self, now=None):
        """Roll call only makes sense around the class: 3 hours before to 8 hours after it starts."""
        now = now or datetime.utcnow()
        return self.is_offline and not self.cancelled \
            and self.start_utc - timedelta(hours=3) <= now <= self.start_utc + timedelta(hours=8)

    def in_attend_window(self, now=None):
        """Students can submit attendance from 3 hours before the class to 8 hours after it starts."""
        now = now or datetime.utcnow()
        return not self.cancelled \
            and self.start_utc - timedelta(hours=3) <= now <= self.start_utc + timedelta(hours=8)

    def __repr__(self):
        return f"<Schedule #{self.id} '{self.title}' at {self.scheduled_at:%Y-%m-%d %H:%M}>"


class ScheduleJoin(db.Model):
    """Records which students have joined a scheduled class (auto-attendance)."""
    __tablename__ = "schedule_join"

    id          = db.Column(db.Integer, primary_key=True)
    schedule_id = db.Column(db.Integer, db.ForeignKey("schedule.id"), nullable=False, index=True)
    student_id  = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    joined_at   = db.Column(db.DateTime, default=datetime.utcnow)
    attendance_id = db.Column(db.Integer, db.ForeignKey("attendance.id"), nullable=True)

    __table_args__ = (
        db.UniqueConstraint("schedule_id", "student_id", name="uq_schedule_student"),
    )


class ScheduleAbsent(db.Model):
    """The teacher set this student as absent for a class. It overrides any attendance record,
    so the streak breaks even when the student submitted something near the class time."""
    __tablename__ = "schedule_absent"

    id          = db.Column(db.Integer, primary_key=True)
    schedule_id = db.Column(db.Integer, db.ForeignKey("schedule.id"), nullable=False, index=True)
    student_id  = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)

    __table_args__ = (
        db.UniqueConstraint("schedule_id", "student_id", name="uq_schedule_absent"),
    )


class StreakEntry(db.Model):
    """One class in a student's streak history, kept for good.

    The streak is read from these rows, not from the Schedule table, so deleting a finished class
    never changes anybody's streak. schedule_id is deliberately NOT a foreign key: when the
    teacher deletes a class it is set to NULL and the row stays as a frozen record."""
    __tablename__ = "streak_entry"

    id          = db.Column(db.Integer, primary_key=True)
    student_id  = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    schedule_id = db.Column(db.Integer, nullable=True, index=True)   # NULL once the class is deleted
    class_at    = db.Column(db.DateTime, nullable=False, index=True) # Schedule.scheduled_at (WIB wall-clock)
    title       = db.Column(db.String(200), default="")
    attended    = db.Column(db.Boolean, nullable=False, default=False)
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)

    __table_args__ = (
        db.UniqueConstraint("student_id", "schedule_id", name="uq_streak_student_schedule"),
    )


class BonusAccess(db.Model):
    """The teacher unlocked one Bonus Course level (HSK 1, 2 or 3) for one student.
    No row = locked. The table is created automatically on start-up."""
    __tablename__ = "bonus_access"

    id         = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("user.id", ondelete="CASCADE"), nullable=False, index=True)
    level      = db.Column(db.Integer, nullable=False)              # 1, 2 or 3 (HSK level)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    __table_args__ = (
        db.UniqueConstraint("student_id", "level", name="uq_bonus_student_level"),
    )


class ScheduleInvite(db.Model):
    """Maps which students are invited to a specific schedule."""
    __tablename__ = "schedule_invite"

    id          = db.Column(db.Integer, primary_key=True)
    schedule_id = db.Column(db.Integer, db.ForeignKey("schedule.id"), nullable=False, index=True)
    student_id  = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)

    __table_args__ = (
        db.UniqueConstraint("schedule_id", "student_id", name="uq_schedule_invite"),
    )



class Quiz(db.Model):
    """A quiz made by a teacher. Questions live in one JSON column."""
    __tablename__ = "quiz"

    id                 = db.Column(db.Integer, primary_key=True)
    teacher_id         = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    title              = db.Column(db.String(200), nullable=False)
    description        = db.Column(db.String(500), default="")
    questions          = db.Column(db.JSON, nullable=False, default=list)
    hide_pinyin        = db.Column(db.Boolean, default=False)
    time_limit_seconds = db.Column(db.Integer, default=0)       # 0 = no timer
    allow_retakes      = db.Column(db.Boolean, default=True)
    assign_all         = db.Column(db.Boolean, default=False)   # visible to every student
    created_at         = db.Column(db.DateTime, default=datetime.utcnow)


class HskKnown(db.Model):
    """One word a student marked as mastered in Bonus Courses (flashcards or the word list).
    Presence of the row = mastered. Created automatically on start-up."""
    __tablename__ = "hsk_known"

    id         = db.Column(db.Integer, primary_key=True)
    user_id    = db.Column(db.Integer, db.ForeignKey("user.id", ondelete="CASCADE"), nullable=False, index=True)
    level      = db.Column(db.Integer, nullable=False)
    n          = db.Column(db.Integer, nullable=False)             # the word's number inside its level
    updated_at = db.Column(db.DateTime, default=datetime.utcnow)

    __table_args__ = (db.UniqueConstraint("user_id", "level", "n", name="uq_hsk_known"),)


class HskActivity(db.Model):
    """How much a student practised one Bonus Courses level: card answers and the last time."""
    __tablename__ = "hsk_activity"

    id      = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id", ondelete="CASCADE"), nullable=False, index=True)
    level   = db.Column(db.Integer, nullable=False)
    reviews = db.Column(db.Integer, default=0)
    last_at = db.Column(db.DateTime, default=datetime.utcnow)

    __table_args__ = (db.UniqueConstraint("user_id", "level", name="uq_hsk_activity"),)


class HskGame(db.Model):
    """Best score and number of plays of one Bonus Courses game per account and level."""
    __tablename__ = "hsk_game"

    id      = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id", ondelete="CASCADE"), nullable=False, index=True)
    level   = db.Column(db.Integer, nullable=False)
    game    = db.Column(db.String(20), nullable=False)       # memory | speed | ladder
    best    = db.Column(db.Integer, default=0)
    plays   = db.Column(db.Integer, default=0)
    last_at = db.Column(db.DateTime, default=datetime.utcnow)

    __table_args__ = (db.UniqueConstraint("user_id", "level", "game", name="uq_hsk_game"),)


class HskStoryEnding(db.Model):
    """One ending of a Story time story that an account has found (so progress follows the student to any phone)."""
    __tablename__ = "hsk_story_ending"

    id        = db.Column(db.Integer, primary_key=True)
    user_id   = db.Column(db.Integer, db.ForeignKey("user.id", ondelete="CASCADE"), nullable=False, index=True)
    level     = db.Column(db.Integer, nullable=False)
    story     = db.Column(db.Integer, nullable=False)          # position of the story in the level's list
    ending    = db.Column(db.String(20), nullable=False)       # node id of the ending, e.g. "e3"
    found_at  = db.Column(db.DateTime, default=datetime.utcnow)

    __table_args__ = (db.UniqueConstraint("user_id", "level", "story", "ending", name="uq_hsk_story_ending"),)


class HskWordStat(db.Model):
    """How often one word was missed by one account (wrong game answers, "Not yet" on a flashcard).
    Only counters, one row per account+level+word, so the teacher can see which words are hard.
    Created automatically on start-up."""
    __tablename__ = "hsk_word_stat"

    id      = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id", ondelete="CASCADE"), nullable=False, index=True)
    level   = db.Column(db.Integer, nullable=False)
    n       = db.Column(db.Integer, nullable=False)
    misses  = db.Column(db.Integer, default=0)
    last_at = db.Column(db.DateTime, default=datetime.utcnow)

    __table_args__ = (db.UniqueConstraint("user_id", "level", "n", name="uq_hsk_word_stat"),)


class QuizStory(db.Model):
    """Optional reading passage for a quiz. When it exists the quiz is shown on ONE page: the story
    on top and every question below it. Separate table so no column migration is needed."""
    __tablename__ = "quiz_story"

    id      = db.Column(db.Integer, primary_key=True)
    quiz_id = db.Column(db.Integer, db.ForeignKey("quiz.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    title   = db.Column(db.String(200), default="")
    text    = db.Column(db.Text, nullable=False)          # the story in hanzi (with pinyin in brackets if the teacher wants)
    pinyin  = db.Column(db.Text, default="")
    meaning = db.Column(db.Text, default="")              # Indonesian translation, shown on request


class QuizAssign(db.Model):
    """A quiz given to one specific student."""
    __tablename__ = "quiz_assign"
    __table_args__ = (db.UniqueConstraint("quiz_id", "student_id", name="uq_quiz_assign"),)

    id          = db.Column(db.Integer, primary_key=True)
    quiz_id     = db.Column(db.Integer, db.ForeignKey("quiz.id"), nullable=False, index=True)
    student_id  = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    assigned_at = db.Column(db.DateTime, default=datetime.utcnow)


class QuizAttempt(db.Model):
    __tablename__ = "quiz_attempt"

    id             = db.Column(db.Integer, primary_key=True)
    quiz_id        = db.Column(db.Integer, db.ForeignKey("quiz.id"), nullable=False, index=True)
    student_id     = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    answers        = db.Column(db.JSON, nullable=False, default=dict)   # {question_id: {value, usedMeaning, answeredAtMs}}
    answer_order   = db.Column(db.JSON, nullable=False, default=list)
    accuracy_score = db.Column(db.Float)
    xp_score       = db.Column(db.Float)
    longest_streak = db.Column(db.Integer, default=0)
    title          = db.Column(db.String(50))
    started_at     = db.Column(db.DateTime, default=datetime.utcnow)
    submitted_at   = db.Column(db.DateTime)


class Notification(db.Model):
    """One in-app notification (the bell). read_at is empty until the person has seen it."""
    __tablename__ = "notification"

    id         = db.Column(db.Integer, primary_key=True)
    user_id    = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    kind       = db.Column(db.String(20), default="info")      # class | quiz | receipt | hsk | student | info
    title      = db.Column(db.String(200), nullable=False)
    body       = db.Column(db.String(300), default="")
    url        = db.Column(db.String(300), default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    read_at    = db.Column(db.DateTime, nullable=True)


class SlideDeck(db.Model):
    """A slide deck the teacher presents on screen share (conversation, material, story and question
    slides). Students never open it: the teacher shares her screen. Slides live in one JSON column.
    Created automatically on start-up (db.create_all), so no migration is needed."""
    __tablename__ = "slide_deck"

    id          = db.Column(db.Integer, primary_key=True)
    teacher_id  = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    title       = db.Column(db.String(200), nullable=False)
    description = db.Column(db.String(500), default="")
    slides      = db.Column(db.JSON, nullable=False, default=list)
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)


class GameSet(db.Model):
    """A word list the teacher made herself (pasted from a chatbot) that the Bonus Courses games can be
    played with. Words live in one JSON column, in the same shape as the HSK word lists.
    Created automatically on start-up (db.create_all)."""
    __tablename__ = "game_set"

    id          = db.Column(db.Integer, primary_key=True)
    teacher_id  = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    title       = db.Column(db.String(200), nullable=False)
    description = db.Column(db.String(500), default="")
    words       = db.Column(db.JSON, nullable=False, default=list)
    reward      = db.Column(db.Integer, default=10)          # points for a first finish of each game; the same again for a great result
    assign_all  = db.Column(db.Boolean, default=False)
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)


class GameSetAssign(db.Model):
    """A game set given to one specific student."""
    __tablename__ = "game_set_assign"
    __table_args__ = (db.UniqueConstraint("set_id", "student_id", name="uq_game_set_assign"),)

    id          = db.Column(db.Integer, primary_key=True)
    set_id      = db.Column(db.Integer, db.ForeignKey("game_set.id", ondelete="CASCADE"), nullable=False, index=True)
    student_id  = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    assigned_at = db.Column(db.DateTime, default=datetime.utcnow)


class GameSetPlay(db.Model):
    """One student's results in one game of one set: best score, times played and the badge points earned.
    The sum of points_awarded over a student's rows is what lifts the badge (see services/gamepoints.py)."""
    __tablename__ = "game_set_play"
    __table_args__ = (db.UniqueConstraint("set_id", "student_id", "game", name="uq_game_set_play"),)

    id             = db.Column(db.Integer, primary_key=True)
    set_id         = db.Column(db.Integer, nullable=False, index=True)   # deliberately NOT a foreign key: deleting a set keeps the points
    student_id     = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    game           = db.Column(db.String(20), nullable=False)
    best           = db.Column(db.Integer, default=0)
    plays          = db.Column(db.Integer, default=0)
    got_play       = db.Column(db.Boolean, default=False)    # the "finished it once" points were paid
    got_great      = db.Column(db.Boolean, default=False)    # the "great result" points were paid
    points_awarded = db.Column(db.Integer, default=0)
    last_at        = db.Column(db.DateTime, default=datetime.utcnow)


class GameSetGames(db.Model):
    """Which games of a game set the teacher wants the students to play. No row = all games are open.
    A separate small table (not a column on game_set) so that no column migration is needed."""
    __tablename__ = "game_set_games"

    set_id = db.Column(db.Integer, primary_key=True)          # not a foreign key, same as GameSetPlay
    games  = db.Column(db.JSON, nullable=False, default=list)


class SlideShare(db.Model):
    """How a slide deck is shared with students: who may open it and what they may see. One row per deck.
    Students open it on their own (/slides/<id>/view); the data they get is filtered on the server according to
    these switches, so hidden pinyin, meanings and answers are never sent to their browser."""
    __tablename__ = "slide_share"

    deck_id       = db.Column(db.Integer, primary_key=True)          # not a foreign key, same style as the game tables
    assign_all    = db.Column(db.Boolean, default=False)
    show_pinyin   = db.Column(db.Boolean, default=True)
    show_meaning  = db.Column(db.Boolean, default=True)
    show_answers  = db.Column(db.Boolean, default=False)            # answers stay hidden until the teacher opens them
    updated_at    = db.Column(db.DateTime, default=datetime.utcnow)


class SlideShareStudent(db.Model):
    """A student a slide deck was shared with (used when the deck is not shared with everyone)."""
    __tablename__ = "slide_share_student"
    __table_args__ = (db.UniqueConstraint("deck_id", "student_id", name="uq_slide_share_student"),)

    id         = db.Column(db.Integer, primary_key=True)
    deck_id    = db.Column(db.Integer, nullable=False, index=True)
    student_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)


class SlideImage(db.Model):
    """A picture of a slide deck, found by its name (slide["image"]["name"]). Kept in the database because the
    server's disk is not permanent. The browser shrinks it before the upload. Created automatically on start-up."""
    __tablename__ = "slide_image"
    __table_args__ = (db.UniqueConstraint("deck_id", "name", name="uq_slide_image"),)

    id         = db.Column(db.Integer, primary_key=True)
    deck_id    = db.Column(db.Integer, nullable=False, index=True)    # not a foreign key, deleted with the deck in code
    name       = db.Column(db.String(60), nullable=False)
    mime       = db.Column(db.String(20), nullable=False)
    data       = db.deferred(db.Column(db.LargeBinary, nullable=False))
    updated_at = db.Column(db.DateTime, default=datetime.utcnow)


class ContentReport(db.Model):
    """One "something is wrong here" mark on study material (word, speaking line, story, slide).
    The teacher exports the open ones as Markdown. Created automatically on start-up (db.create_all)."""
    __tablename__ = "content_report"

    id         = db.Column(db.Integer, primary_key=True)
    user_id    = db.Column(db.Integer, db.ForeignKey("user.id", ondelete="CASCADE"), nullable=False, index=True)
    owner_id   = db.Column(db.Integer)                                 # slides: the teacher who owns the deck
    source     = db.Column(db.String(10), nullable=False)              # word | speaking | story | slide
    level      = db.Column(db.Integer, nullable=False, default=0)      # HSK level, 0 = unknown
    ref        = db.Column(db.String(80), nullable=False)              # where: word number, "lesson:dialogue:2", ...
    title      = db.Column(db.String(200), default="")
    categories = db.Column(db.String(200), default="")                 # comma-separated keys
    note       = db.Column(db.String(1000), default="")
    snapshot   = db.Column(db.JSON)                                    # the content as it was when reported
    status     = db.Column(db.String(10), nullable=False, default="open")   # open | fixed
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow)


class InactiveStudent(db.Model):
    """A student the teacher switched off: no new pay-first invoices are issued for them."""
    id         = db.Column(db.Integer, primary_key=True)
    teacher_id = db.Column(db.Integer, db.ForeignKey("user.id", ondelete="CASCADE"), nullable=False, index=True)
    student_id = db.Column(db.Integer, db.ForeignKey("user.id", ondelete="CASCADE"), nullable=False, index=True)
