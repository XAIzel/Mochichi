import reflex as rx
from mochichi_scheduler.state import BaseState
from mochichi_scheduler.components.sidebar import sidebar


# ==========================================
# 1. LOCAL UI TAB STATE (Preserves sidebar.py compatibility)
# ==========================================
class FacultyState(BaseState):
    current_tab: str = "Overview"

    def set_tab(self, tab_name: str):
        self.current_tab = tab_name


# ==========================================
# 2. HEADER & LIVE AVAILABILITY DROPDOWN
# ==========================================
def live_availability_dropdown() -> rx.Component:
    def menu_item(hex_color: str, db_color: str, text: str) -> rx.Component:
        return rx.menu.item(
            rx.hstack(
                rx.icon("circle", color=hex_color, fill=hex_color, size=14),
                rx.text(text, weight="bold", color="#374151"),
                align="center",
                spacing="3",
            ),
            on_click=lambda: BaseState.change_faculty_status(text, db_color),
            padding="2",
            cursor="pointer",
        )

    return rx.menu.root(
        rx.menu.trigger(
            rx.button(
                rx.icon(
                    "circle",
                    color=BaseState.faculty_status_hex,
                    size=14,
                    fill=BaseState.faculty_status_hex,
                ),
                BaseState.faculty_status_text,
                variant="surface",
                color="#111827",
                background_color="#FDFBF7",
                border="1px solid #E5E7EB",
                radius="full",
                cursor="pointer",
                padding="2 4",
            ),
        ),
        rx.menu.content(
            menu_item("#16A34A", "green", "Available"),
            menu_item("#EAB308", "yellow", "In Class"),
            menu_item("#EF4444", "red", "Do not Disturb"),
            menu_item("#8B5CF6", "purple", "Out of office"),
            menu_item("#F97316", "orange", "Busy"),
            style={"background_color": "#FDFBF7", "border_radius": "12px"},
        ),
    )


def top_header() -> rx.Component:
    return rx.flex(
        rx.hstack(
            rx.box(
                rx.text(BaseState.user_initials, color="white", weight="bold"),
                background_color="#BE123C",
                padding="4px 10px",
                border_radius="6px",
            ),
            rx.text("Mochichi Scheduler", weight="bold", color="#111827", size="3"),
            align="center",
            spacing="3",
        ),
        rx.spacer(),
        live_availability_dropdown(),
        width="100%",
        height="70px",
        padding="0 24px",
        background_color="white",
        border_bottom="1px solid #E5E7EB",
        align="center",
        flex_shrink="0",
    )


# ==========================================
# 3. REUSABLE UI COMPONENTS (Dynamic & Wired)
# ==========================================
def status_badge(status: rx.Var[str]) -> rx.Component:
    return rx.match(
        status,
        (
            "Requested",
            rx.badge("Requested", color="#CA8A04", bg="#FEF08A", radius="medium", size="2", padding="1 3"),
        ),
        (
            "Cancelled",
            rx.badge("Cancelled", color="#DC2626", bg="#FECACA", radius="medium", size="2", padding="1 3"),
        ),
        rx.badge(status, color="#16A34A", bg="#BBF7D0", radius="medium", size="2", padding="1 3"),
    )


def action_icons(appointment_id: rx.Var[str], status: rx.Var[str]) -> rx.Component:
    red_btn = rx.box(
        rx.icon("x", size=14, color="#DC2626", stroke_width=3),
        bg="#FEE2E2",
        padding="4px 10px",
        border_radius="8px",
        cursor="pointer",
        _hover={"bg": "#FECACA"},
        on_click=lambda: BaseState.cancel_appointment(appointment_id),
    )
    green_btn = rx.box(
        rx.icon("check", size=14, color="#16A34A", stroke_width=3),
        bg="#DCFCE7",
        padding="4px 10px",
        border_radius="8px",
        cursor="pointer",
        _hover={"bg": "#BBF7D0"},
        on_click=lambda: BaseState.approve_appointment(appointment_id),
    )

    return rx.cond(
        status == "Requested",
        rx.hstack(red_btn, green_btn, spacing="2"),
        rx.cond(status == "Cancelled", red_btn, green_btn),
    )


def table_header() -> rx.Component:
    return rx.hstack(
        rx.box(rx.text("Students", weight="bold", size="2", color="#111827"), width="150px", flex_shrink="0"),
        rx.box(rx.text("Section", weight="bold", size="2", color="#111827"), width="90px", flex_shrink="0"),
        rx.box(rx.text("Dates/Time", weight="bold", size="2", color="#111827"), width="160px", flex_shrink="0"),
        rx.box(rx.text("Approval", weight="bold", size="2", color="#111827"), width="180px", flex_shrink="0"),
        rx.box(rx.text("Location", weight="bold", size="2", color="#111827"), width="110px", flex_shrink="0"),
        rx.box(rx.text("Visit reason", weight="bold", size="2", color="#111827"), flex="1", min_width="150px"),
        border_bottom="1px solid #E5E7EB",
        padding_bottom="2",
        width="100%",
        align="center",
    )


def dynamic_table_row(item: dict[str, str]) -> rx.Component:
    return rx.hstack(
        rx.box(rx.text(item["student_name"], size="2", color="#374151"), width="150px", flex_shrink="0"),
        rx.box(rx.text(item["section"], size="2", color="#374151"), width="90px", flex_shrink="0"),
        rx.box(rx.text(item["datetime_display"], size="2", color="#374151"), width="160px", flex_shrink="0"),
        rx.box(
            rx.hstack(
                status_badge(item["status"]),
                action_icons(item["appointment_id"], item["status"]),
                spacing="2",
                align="center",
            ),
            width="180px",
            flex_shrink="0",
        ),
        rx.box(rx.text(item["location"], size="2", color="#374151"), width="110px", flex_shrink="0"),
        rx.box(rx.text(item["visit_reason"], size="2", color="#374151"), flex="1", min_width="150px"),
        align="center",
        padding_y="3",
        border_bottom="1px solid #F3F4F6",
        width="100%",
    )


def reschedule_modal() -> rx.Component:
    """Controlled modal that saves the rescheduled date & time to Supabase."""
    return rx.dialog.root(
        rx.dialog.content(
            rx.flex(
                rx.dialog.title(
                    "Reschedule Appointment",
                    style={"color": "#111827", "margin": "0", "font_weight": "bold"},
                ),
                rx.icon(
                    "x",
                    color="#DC2626",
                    size=22,
                    stroke_width=3,
                    cursor="pointer",
                    on_click=BaseState.close_reschedule_modal,
                ),
                justify="between",
                align="center",
                margin_bottom="4",
            ),
            rx.text(
                "Student: ",
                rx.text.span(BaseState.reschedule_student_name, weight="bold"),
                margin_bottom="4",
                color="#374151",
            ),
            rx.text("New date:", size="2", weight="bold", color="#111827"),
            rx.input(
                type="date",
                value=BaseState.reschedule_new_date,
                on_change=BaseState.set_reschedule_new_date,
                margin_bottom="3",
                radius="full",
                border="1.5px solid #111827",
                bg="white",
                color="#111827",
                width="100%",
            ),
            rx.text("New time:", size="2", weight="bold", color="#111827"),
            rx.input(
                type="time",
                value=BaseState.reschedule_new_time,
                on_change=BaseState.set_reschedule_new_time,
                margin_bottom="5",
                radius="full",
                border="1.5px solid #111827",
                bg="white",
                color="#111827",
                width="100%",
            ),
            rx.flex(
                rx.button(
                    "Cancel",
                    bg="#FECACA",
                    color="#DC2626",
                    radius="full",
                    padding="4 6",
                    cursor="pointer",
                    on_click=BaseState.close_reschedule_modal,
                    _hover={"opacity": 0.8},
                ),
                rx.button(
                    "Confirmed",
                    bg="#DCFCE7",
                    color="#16A34A",
                    radius="full",
                    padding="4 6",
                    cursor="pointer",
                    on_click=BaseState.confirm_reschedule,
                    _hover={"opacity": 0.8},
                ),
                spacing="4",
                justify="center",
                width="100%",
            ),
            style={"max_width": "360px", "border_radius": "16px", "background_color": "#FDFBF7"},
        ),
        open=BaseState.reschedule_modal_open,
    )


# ==========================================
# 4. TAB VIEWS
# ==========================================
def overview_view() -> rx.Component:
    return rx.flex(
        rx.box(
            rx.text("Upcoming Work Context", weight="bold", size="4", margin_bottom="4", color="#111827"),
            rx.grid(
                rx.vstack(
                    rx.text(BaseState.faculty_confirmed_count.to_string(), size="7", weight="bold", color="#111827"),
                    rx.text("Confirmed Appointments", size="1", color="#374151"),
                    bg="#FCE7F3",
                    padding="4",
                    border_radius="12px",
                    height="110px",
                    align="start",
                ),
                rx.vstack(
                    rx.text(BaseState.faculty_blocked_count.to_string(), size="7", weight="bold", color="#111827"),
                    rx.text("Blocked Time Slots", size="1", color="#374151"),
                    bg="#FEF3C7",
                    padding="4",
                    border_radius="12px",
                    height="110px",
                    align="start",
                ),
                rx.vstack(
                    rx.text(BaseState.faculty_open_slots_count.to_string(), size="7", weight="bold", color="#111827"),
                    rx.text("Open Available Slots", size="1", color="#374151"),
                    bg="#E0F2FE",
                    padding="4",
                    border_radius="12px",
                    height="110px",
                    align="start",
                ),
                rx.vstack(
                    rx.text(BaseState.faculty_completed_count.to_string(), size="7", weight="bold", color="#111827"),
                    rx.text("Completed Session", size="1", color="#374151"),
                    bg="#DCFCE7",
                    padding="4",
                    border_radius="12px",
                    height="110px",
                    align="start",
                ),
                columns="2",
                spacing="3",
            ),
            bg="white",
            padding="6",
            border_radius="16px",
            border="1px solid #E5E7EB",
            width="380px",
            flex_shrink="0",
            box_shadow="0 4px 6px -1px rgba(0, 0, 0, 0.05)",
        ),
        rx.box(
            table_header(),
            rx.text("Approval Quick View", size="1", color="#6B7280", margin_bottom="3", margin_top="1"),
            rx.cond(
                BaseState.faculty_pending_appointments.length() > 0,
                rx.vstack(
                    rx.foreach(BaseState.faculty_pending_appointments, dynamic_table_row),
                    spacing="1",
                    width="100%",
                ),
                rx.center(
                    rx.text("No pending student requests yet.", size="2", color="#9CA3AF"),
                    padding_y="10",
                    width="100%",
                ),
            ),
            bg="white",
            padding="6",
            border_radius="16px",
            border="1px solid #E5E7EB",
            flex="1",
            min_width="760px",
            overflow_x="auto",
            box_shadow="0 4px 6px -1px rgba(0, 0, 0, 0.05)",
        ),
        direction="row",
        gap="24px",
        align_items="flex-start",
        width="100%",
        max_width="1200px",
    )


def confirmed_appointments_view() -> rx.Component:
    def confirmed_row(item: dict[str, str]) -> rx.Component:
        return rx.box(
            rx.hstack(
                rx.text(
                    item["student_name"],
                    " | ",
                    item["datetime_display"],
                    weight="bold",
                    size="2",
                    color="#374151",
                ),
                rx.spacer(),
                rx.text("Section: ", item["section"], color="#4B5563", size="2"),
                width="100%",
            ),
            rx.hstack(
                rx.text("Visit Reason: ", item["visit_reason"], color="#4B5563", size="2"),
                rx.spacer(),
                rx.vstack(
                    rx.text("Loc. ", item["location"], size="2", color="#4B5563", align="right", width="100%"),
                    rx.hstack(
                        rx.badge(
                            "Reschedule",
                            bg="#FEF08A",
                            color="#CA8A04",
                            cursor="pointer",
                            padding="1 3",
                            radius="full",
                            on_click=lambda: BaseState.open_reschedule_modal(
                                item["appointment_id"], item["student_name"]
                            ),
                        ),
                        rx.badge(
                            "Cancel",
                            bg="#FECACA",
                            color="#DC2626",
                            cursor="pointer",
                            padding="1 3",
                            radius="full",
                            on_click=lambda: BaseState.cancel_appointment(item["appointment_id"]),
                        ),
                    ),
                    align_items="flex-end",
                ),
                width="100%",
                margin_top="2",
            ),
            width="100%",
            padding="4",
            bg="#FDFBF7",
            border_radius="8px",
            border="1px solid #F3F4F6",
        )

    return rx.box(
        rx.text(
            "Confirmed Schedule & Appointments",
            weight="bold",
            size="4",
            align="center",
            margin_bottom="6",
            color="#111827",
        ),
        rx.cond(
            BaseState.faculty_confirmed_appointments.length() > 0,
            rx.vstack(
                rx.foreach(BaseState.faculty_confirmed_appointments, confirmed_row),
                spacing="4",
                width="100%",
            ),
            rx.center(
                rx.text("No confirmed appointments yet.", size="2", color="#9CA3AF"),
                padding_y="10",
                width="100%",
            ),
        ),
        bg="white",
        padding="8",
        border_radius="16px",
        border="1px solid #E5E7EB",
        width="100%",
        max_width="950px",
        box_shadow="0 4px 6px -1px rgba(0, 0, 0, 0.05)",
    )


def full_approval_view() -> rx.Component:
    return rx.box(
        table_header(),
        rx.text("Approval Queue", size="1", color="#6B7280", margin_bottom="3", margin_top="1"),
        rx.cond(
            BaseState.faculty_pending_appointments.length() > 0,
            rx.vstack(
                rx.foreach(BaseState.faculty_pending_appointments, dynamic_table_row),
                spacing="1",
                width="100%",
            ),
            rx.center(
                rx.text("No pending student requests to approve.", size="2", color="#9CA3AF"),
                padding_y="10",
                width="100%",
            ),
        ),
        bg="white",
        padding="8",
        border_radius="16px",
        border="1px solid #E5E7EB",
        width="100%",
        max_width="1000px",
        overflow_x="auto",
        box_shadow="0 4px 6px -1px rgba(0, 0, 0, 0.05)",
    )


def actions_view() -> rx.Component:
    def slot_pill(slot: dict[str, str]) -> rx.Component:
        return rx.hstack(
            rx.text(slot["day_of_week"], weight="bold", size="2", color="#111827"),
            rx.text(slot["start_time"], " - ", slot["end_time"], size="2", color="#374151"),
            rx.text("(", slot["location"], ")", size="2", color="#6B7280"),
            rx.spacer(),
            rx.badge(slot["slot_status"], color_scheme="blue", variant="soft"),
            width="100%",
            padding="3",
            bg="#FDFBF7",
            border="1px solid #E5E7EB",
            border_radius="10px",
            align="center",
        )

    return rx.vstack(
        rx.box(
            rx.hstack(
                rx.box(rx.icon("circle-plus", size=20, color="#10B981"), bg="#ECFDF5", padding="2", border_radius="8px"),
                rx.vstack(
                    rx.text("Add Available Slots", weight="bold", size="3", color="#111827"),
                    rx.text("Create new open consultation hours for students", size="2", color="#6B7280"),
                    spacing="0",
                ),
                align="center",
                margin_bottom="4",
            ),
            rx.divider(margin_bottom="6"),
            rx.vstack(
                rx.text("Day of Week", weight="bold", size="2", color="#374151"),
                rx.input(
                    placeholder="e.g. Monday",
                    value=BaseState.slot_day_of_week,
                    on_change=BaseState.set_slot_day_of_week,
                    width="100%",
                    bg="#FDFBF7",
                    border_color="#E5E7EB",
                    color="#111827",
                    radius="large",
                ),
                rx.hstack(
                    rx.vstack(
                        rx.text("Start Time", weight="bold", size="2", color="#374151"),
                        rx.input(
                            type="time",
                            value=BaseState.slot_start_time,
                            on_change=BaseState.set_slot_start_time,
                            bg="#FDFBF7",
                            color="#111827",
                            radius="large",
                            width="100%",
                        ),
                        width="100%",
                    ),
                    rx.vstack(
                        rx.text("End Time", weight="bold", size="2", color="#374151"),
                        rx.input(
                            type="time",
                            value=BaseState.slot_end_time,
                            on_change=BaseState.set_slot_end_time,
                            bg="#FDFBF7",
                            color="#111827",
                            radius="large",
                            width="100%",
                        ),
                        width="100%",
                    ),
                    spacing="4",
                    width="100%",
                    margin_top="2",
                ),
                rx.text("Consultation Location", weight="bold", size="2", color="#374151", margin_top="2"),
                rx.input(
                    placeholder="e.g. Faculty Office",
                    value=BaseState.slot_location,
                    on_change=BaseState.set_slot_location,
                    width="100%",
                    bg="#FDFBF7",
                    border_color="#E5E7EB",
                    color="#111827",
                    radius="large",
                ),
                rx.button(
                    rx.icon("circle-plus", size=16),
                    "Publish Available Slot",
                    on_click=BaseState.publish_available_slot,
                    width="100%",
                    bg="#854D0E",
                    color="white",
                    radius="large",
                    margin_top="6",
                    padding="4",
                    cursor="pointer",
                    _hover={"bg": "#713F12"},
                ),
                rx.cond(
                    BaseState.slot_feedback_msg != "",
                    rx.text(
                        BaseState.slot_feedback_msg,
                        size="2",
                        weight="bold",
                        color=rx.cond(BaseState.slot_feedback_is_error, "#DC2626", "#16A34A"),
                        margin_top="2",
                    ),
                ),
                align_items="start",
                width="100%",
            ),
            bg="white",
            padding="8",
            border_radius="16px",
            border="1px solid #E5E7EB",
            width="100%",
            box_shadow="0 4px 6px -1px rgba(0, 0, 0, 0.05)",
        ),
        rx.cond(
            BaseState.faculty_published_slots.length() > 0,
            rx.box(
                rx.text("Your Published Consultation Slots", weight="bold", size="3", color="#111827", margin_bottom="3"),
                rx.vstack(
                    rx.foreach(BaseState.faculty_published_slots, slot_pill),
                    spacing="2",
                    width="100%",
                ),
                bg="white",
                padding="6",
                border_radius="16px",
                border="1px solid #E5E7EB",
                width="100%",
                box_shadow="0 4px 6px -1px rgba(0, 0, 0, 0.05)",
            ),
        ),
        width="100%",
        max_width="650px",
        spacing="5",
    )


# ==========================================
# 5. MAIN LAYOUT
# ==========================================
def faculty_dashboard_view() -> rx.Component:
    return rx.flex(
        sidebar(active_page=FacultyState.current_tab),
        rx.flex(
            top_header(),
            rx.box(
                rx.match(
                    FacultyState.current_tab,
                    ("Overview", overview_view()),
                    ("View all Confirmed Appointments", confirmed_appointments_view()),
                    ("Approval", full_approval_view()),
                    ("Actions", actions_view()),
                    overview_view(),
                ),
                width="100%",
                padding="8",
                height="calc(100vh - 70px)",
                overflow_y="auto",
                display="flex",
                justify_content="center",
            ),
            direction="column",
            width="100%",
            height="100vh",
            background_color="#F8F6F0",
        ),
        reschedule_modal(),
        direction="row",
        width="100%",
        height="100vh",
    )


@rx.page(route="/faculty-dashboard", title="Faculty Dashboard | Mochichi", on_load=BaseState.load_faculty_dashboard)
def faculty_dashboard_page() -> rx.Component:
    return rx.box(
        rx.html("<style>body { margin: 0; padding: 0; background-color: #F8F6F0; }</style>"),
        faculty_dashboard_view(),
    )