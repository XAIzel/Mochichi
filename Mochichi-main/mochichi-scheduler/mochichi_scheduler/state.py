import reflex as rx
from datetime import datetime, timedelta
from typing import Any
from mochichi_scheduler.utils.supabase_client import supabase


class BaseState(rx.State):
    """Global application state shell (Wired to Supabase for Phase 2)."""

    # Global User Identity
    user_id: str = ""
    user_name: str = "Aisha Nakamura"
    user_email: str = "aisha.nakamura@lspu.edu.ph"
    user_role: str = "student"  # 'student' | 'faculty' | 'admin'
    user_department: str = "College of Computer Studies"

    is_loading: bool = False

    @rx.var
    def user_initials(self) -> str:
        """Role badge label matching sidebar cards (Stud / Prof / Admin)."""
        if self.user_role == "faculty":
            return "Prof"
        if self.user_role == "admin":
            return "Admin"
        return "Stud"

    # ==========================================================
    # STUDENT DASHBOARD STATE & FUNCTIONS
    # ==========================================================
    student_confirmed_count: int = 0
    student_requested_count: int = 0
    student_pending_count: int = 0
    student_cancelled_count: int = 0

    student_appointments: list[dict[str, str]] = []
    faculty_list: list[dict[str, str]] = []
    
    chat_messages: list[dict[str, str]] = [
        {
            "sender": "mochichi",
            "text": "Hi! I can help you schedule an appointment. Which professor would you like to meet?",
        }
    ]

    def load_student_faculty_directory(self):
        """Fetches faculty list with live slot counts from Supabase."""
        if not supabase:
            return
        
        try:
            # Get active faculty
            users_res = supabase.table("users").select("*").eq("role", "faculty").execute()
            faculty = users_res.data or []
            
            # Get all open schedules to count available slots
            sched_res = supabase.table("schedules").select("*").eq("slot_status", "open").execute()
            schedules = sched_res.data or []

            fac_list = []
            for f in faculty:
                fac_id = str(f.get("user_id", ""))
                open_slots = len([s for s in schedules if str(s.get("faculty_id", "")) == fac_id])
                
                status = f.get("status_text", "Available")
                if open_slots == 0 and status == "Available":
                    status = "Busy"
                    
                fac_list.append({
                    "name": f.get("full_name", "Unknown Professor"),
                    "department": f.get("department", "College of Computer Studies"),
                    "status": status,
                    "status_color": f.get("status_color", "green"),
                    "open_slots_count": str(open_slots)
                })
            
            self.faculty_list = fac_list
        except Exception as e:
            print(f"Error loading faculty directory: {e}")

    def load_student_dashboard(self):
        """Fetches student appointments and updates the Upcoming Bookings table."""
        if not supabase or not self.user_id:
            return

        try:
            # Build faculty lookup map
            users_res = supabase.table("users").select("user_id, full_name").execute()
            name_map = {str(u["user_id"]): u.get("full_name", "Professor") for u in (users_res.data or [])}

            # Fetch student's own appointments
            app_res = supabase.table("appointments").select("*").eq("student_id", self.user_id).order("appointment_date").execute()
            appointments = app_res.data or []

            my_appointments = []
            pending_count, confirmed_count, cancelled_count = 0, 0, 0

            for a in appointments:
                raw_status = str(a.get("status", "pending")).lower()
                fac_name = name_map.get(str(a.get("faculty_id", "")), "Professor")
                app_date = str(a.get("appointment_date", ""))
                start_t = str(a.get("start_time", ""))[:5]
                end_t = str(a.get("end_time", ""))[:5]
                time_range = f"{start_t} - {end_t}" if end_t else start_t

                if raw_status in ["pending", "requested"]:
                    status_display = "Requested"
                    pending_count += 1
                elif raw_status in ["confirmed", "rescheduled"]:
                    status_display = "Confirmed"
                    confirmed_count += 1
                elif raw_status == "cancelled":
                    cancelled_count += 1
                    continue

                if raw_status not in ["cancelled", "completed"]:
                    my_appointments.append({
                        "appointment_id": str(a.get("appointment_id", "")),
                        "professor": fac_name,
                        "datetime_display": f"{app_date} | {time_range}",
                        "status": status_display,
                        "location": str(a.get("location") or "Faculty Office"),
                        "visit_reason": str(a.get("visit_reason") or "Consultation"),
                    })

            self.student_appointments = my_appointments
            self.student_pending_count = pending_count
            self.student_confirmed_count = confirmed_count
            self.student_cancelled_count = cancelled_count
            self.student_requested_count = pending_count

        except Exception as e:
            print(f"Error loading student dashboard: {e}")

    def student_cancel_appointment(self, appointment_id: str):
        """Allows a student to cancel their own requested/confirmed booking and frees the slot."""
        if not supabase or not appointment_id:
            return
        try:
            app_res = supabase.table("appointments").select("schedule_id").eq("appointment_id", appointment_id).execute()
            schedule_id = app_res.data[0].get("schedule_id") if app_res.data else None

            supabase.table("appointments").update({"status": "cancelled"}).eq("appointment_id", appointment_id).execute()

            if schedule_id:
                supabase.table("schedules").update({"slot_status": "open"}).eq("schedule_id", schedule_id).execute()

            self.load_student_dashboard()
        except Exception as e:
            print(f"Error student cancelling: {e}")

    # ==========================================================
    # FACULTY DASHBOARD STATE (REAL SUPABASE INTEGRATION)
    # ==========================================================

    faculty_confirmed_count: int = 0
    faculty_blocked_count: int = 0
    faculty_open_slots_count: int = 0
    faculty_completed_count: int = 0

    faculty_pending_appointments: list[dict[str, str]] = []
    faculty_confirmed_appointments: list[dict[str, str]] = []
    faculty_published_slots: list[dict[str, str]] = []

    slot_day_of_week: str = ""
    slot_start_time: str = ""
    slot_end_time: str = ""
    slot_location: str = ""
    slot_feedback_msg: str = ""
    slot_feedback_is_error: bool = False

    def set_slot_day_of_week(self, val: str):
        self.slot_day_of_week = val

    def set_slot_start_time(self, val: str):
        self.slot_start_time = val

    def set_slot_end_time(self, val: str):
        self.slot_end_time = val

    def set_slot_location(self, val: str):
        self.slot_location = val

    faculty_status_text: str = "Available"
    faculty_status_color: str = "green"

    @rx.var
    def faculty_status_hex(self) -> str:
        color_map = {
            "green": "#16A34A",
            "yellow": "#EAB308",
            "red": "#EF4444",
            "purple": "#8B5CF6",
            "orange": "#F97316",
        }
        return color_map.get(self.faculty_status_color, "#16A34A")

    reschedule_modal_open: bool = False
    reschedule_appointment_id: str = ""
    reschedule_student_name: str = ""
    reschedule_new_date: str = ""
    reschedule_new_time: str = ""

    def open_reschedule_modal(self, appointment_id: str, student_name: str):
        self.reschedule_appointment_id = appointment_id
        self.reschedule_student_name = student_name
        self.reschedule_new_date = ""
        self.reschedule_new_time = ""
        self.reschedule_modal_open = True

    def close_reschedule_modal(self):
        self.reschedule_modal_open = False
        self.reschedule_appointment_id = ""
        self.reschedule_student_name = ""
        self.reschedule_new_date = ""
        self.reschedule_new_time = ""

    def set_reschedule_new_date(self, val: str):
        self.reschedule_new_date = val

    def set_reschedule_new_time(self, val: str):
        self.reschedule_new_time = val

    def load_faculty_dashboard(self):
        if not supabase or not self.user_id:
            return

        try:
            user_res = (
                supabase.table("users")
                .select("status_text, status_color")
                .eq("user_id", self.user_id)
                .execute()
            )
            if user_res.data:
                self.faculty_status_text = user_res.data[0].get("status_text") or "Available"
                self.faculty_status_color = user_res.data[0].get("status_color") or "green"

            sched_res = (
                supabase.table("schedules")
                .select("*")
                .eq("faculty_id", self.user_id)
                .order("created_at", desc=True)
                .execute()
            )
            schedules = sched_res.data or []
            self.faculty_open_slots_count = len(
                [s for s in schedules if s.get("slot_status") == "open"]
            )
            self.faculty_blocked_count = len(
                [s for s in schedules if s.get("slot_status") == "closed"]
            )

            formatted_slots: list[dict[str, str]] = []
            for s in schedules:
                formatted_slots.append(
                    {
                        "schedule_id": str(s.get("schedule_id", "")),
                        "day_of_week": str(s.get("day_of_week") or s.get("available_day") or ""),
                        "start_time": str(s.get("start_time", ""))[:5],
                        "end_time": str(s.get("end_time", ""))[:5],
                        "location": str(s.get("location", "Faculty Room")),
                        "slot_status": str(s.get("slot_status", "open")).capitalize(),
                    }
                )
            self.faculty_published_slots = formatted_slots

            users_res = supabase.table("users").select("user_id, full_name").execute()
            name_map = {
                str(u["user_id"]): u.get("full_name", "Student")
                for u in (users_res.data or [])
            }

            app_res = (
                supabase.table("appointments")
                .select("*")
                .eq("faculty_id", self.user_id)
                .order("appointment_date", desc=False)
                .execute()
            )
            appointments = app_res.data or []

            pending_list: list[dict[str, str]] = []
            confirmed_list: list[dict[str, str]] = []
            completed_count = 0

            for a in appointments:
                raw_status = str(a.get("status", "pending")).lower()
                student_id = str(a.get("student_id", ""))
                student_name = name_map.get(student_id, "Student")
                app_date = str(a.get("appointment_date", ""))
                start_t = str(a.get("start_time", ""))[:5]
                end_t = str(a.get("end_time", ""))[:5]
                time_range = f"{start_t} - {end_t}" if end_t else start_t

                item = {
                    "appointment_id": str(a.get("appointment_id", "")),
                    "schedule_id": str(a.get("schedule_id") or ""),
                    "student_name": student_name,
                    "section": str(a.get("section") or "N/A"),
                    "datetime_display": f"{app_date} | {time_range}",
                    "status": "Requested" if raw_status == "pending" else raw_status.capitalize(),
                    "location": str(a.get("location") or "Faculty Room"),
                    "visit_reason": str(a.get("visit_reason") or "Consultation"),
                }

                if raw_status == "pending":
                    pending_list.append(item)
                elif raw_status in ("confirmed", "rescheduled"):
                    confirmed_list.append(item)
                elif raw_status == "completed":
                    completed_count += 1

            self.faculty_pending_appointments = pending_list
            self.faculty_confirmed_appointments = confirmed_list
            self.faculty_confirmed_count = len(confirmed_list)
            self.faculty_completed_count = completed_count

        except Exception as e:
            print(f"Error loading faculty dashboard: {e}")

    def publish_available_slot(self):
        self.slot_feedback_msg = ""
        if not supabase or not self.user_id:
            self.slot_feedback_is_error = True
            self.slot_feedback_msg = "Error: Please sign in as faculty first."
            return

        if (
            not self.slot_day_of_week.strip()
            or not self.slot_start_time.strip()
            or not self.slot_end_time.strip()
            or not self.slot_location.strip()
        ):
            self.slot_feedback_is_error = True
            self.slot_feedback_msg = "Please fill in all fields before publishing."
            return

        try:
            day_value = self.slot_day_of_week.strip()
            supabase.table("schedules").insert(
                {
                    "faculty_id": self.user_id,
                    "day_of_week": day_value,
                    "available_day": day_value,
                    "start_time": self.slot_start_time.strip(),
                    "end_time": self.slot_end_time.strip(),
                    "location": self.slot_location.strip(),
                    "status_badge": self.faculty_status_color,
                    "slot_status": "open",
                }
            ).execute()

            self.slot_day_of_week = ""
            self.slot_start_time = ""
            self.slot_end_time = ""
            self.slot_location = ""
            self.slot_feedback_is_error = False
            self.slot_feedback_msg = "Available slot published successfully!"

            self.load_faculty_dashboard()
        except Exception as e:
            print(f"Error publishing slot: {e}")
            self.slot_feedback_is_error = True
            self.slot_feedback_msg = f"Database Error: {e}"

    def change_faculty_status(self, status_text: str, status_color: str):
        self.faculty_status_text = status_text
        self.faculty_status_color = status_color

        if not supabase or not self.user_id:
            return

        try:
            supabase.table("users").update(
                {
                    "status_text": status_text,
                    "status_color": status_color,
                }
            ).eq("user_id", self.user_id).execute()
        except Exception as e:
            print(f"Status Update Error: {e}")

    def approve_appointment(self, appointment_id: str):
        if not supabase or not appointment_id:
            return
        try:
            supabase.table("appointments").update({"status": "confirmed"}).eq(
                "appointment_id", appointment_id
            ).execute()
            self.load_faculty_dashboard()
        except Exception as e:
            print(f"Error approving appointment: {e}")

    def cancel_appointment(self, appointment_id: str):
        if not supabase or not appointment_id:
            return
        try:
            app_res = (
                supabase.table("appointments")
                .select("schedule_id")
                .eq("appointment_id", appointment_id)
                .execute()
            )
            schedule_id = app_res.data[0].get("schedule_id") if app_res.data else None

            supabase.table("appointments").update({"status": "cancelled"}).eq(
                "appointment_id", appointment_id
            ).execute()

            if schedule_id:
                supabase.table("schedules").update({"slot_status": "open"}).eq(
                    "schedule_id", schedule_id
                ).execute()

            self.load_faculty_dashboard()
        except Exception as e:
            print(f"Error cancelling appointment: {e}")

    def confirm_reschedule(self):
        if (
            not supabase
            or not self.reschedule_appointment_id
            or not self.reschedule_new_date
            or not self.reschedule_new_time
        ):
            return

        try:
            start_dt = datetime.strptime(self.reschedule_new_time[:5], "%H:%M")
            end_time_str = (start_dt + timedelta(minutes=30)).strftime("%H:%M")

            supabase.table("appointments").update(
                {
                    "appointment_date": self.reschedule_new_date,
                    "start_time": self.reschedule_new_time[:5],
                    "end_time": end_time_str,
                    "status": "rescheduled",
                }
            ).eq("appointment_id", self.reschedule_appointment_id).execute()

            self.close_reschedule_modal()
            self.load_faculty_dashboard()
        except Exception as e:
            print(f"Error rescheduling appointment: {e}")

    # ==========================================================
    # --- LIVE SUPABASE ADMIN DIRECTORY ---
    # ==========================================================
    admin_directory_users: list[dict[str, Any]] = []

    def load_admin_directory(self):
        self.is_loading = True
        yield

        if supabase:
            try:
                response = supabase.table("users").select("*").execute()
                users_data = response.data

                formatted_users = []
                for u in users_data:
                    raw_id = str(u.get("user_id", ""))
                    clean_id = f"MU-{raw_id[:5].upper()}" if raw_id else "MU-00000"

                    formatted_users.append(
                        {
                            "user_id": raw_id,
                            "display_id": clean_id,
                            "full_name": u.get("full_name", "Unknown"),
                            "role_label": str(u.get("role", "N/A")).capitalize(),
                            "department": u.get("department", "N/A"),
                            "email": u.get("email", ""),
                            "is_active": bool(u.get("is_active", True)),
                        }
                    )
                self.admin_directory_users = formatted_users
            except Exception as e:
                print(f"Supabase Fetch Error: {e}")

        self.is_loading = False
        yield

    def toggle_user_active(self, display_id: str, new_status: bool):
        if not supabase:
            return

        target_user_id = None
        updated_users = []

        for user in self.admin_directory_users:
            if user["display_id"] == display_id:
                target_user_id = user["user_id"]
                user["is_active"] = new_status
            updated_users.append(user)

        self.admin_directory_users = updated_users

        if target_user_id:
            try:
                supabase.table("users").update({"is_active": new_status}).eq(
                    "user_id", target_user_id
                ).execute()
            except Exception as e:
                print(f"Supabase Update Error: {e}")