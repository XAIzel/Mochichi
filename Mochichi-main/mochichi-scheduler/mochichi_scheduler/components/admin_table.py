import reflex as rx
from typing import Callable, Any


def _role_badge(role: rx.Var[str]) -> rx.Component:
    return rx.cond(
        role == "Faculty",
        rx.badge("Faculty", color_scheme="amber", variant="soft", radius="medium"),
        rx.cond(
            role == "Admin",
            rx.badge("Admin", color_scheme="purple", variant="soft", radius="medium"),
            rx.badge("Student", color_scheme="indigo", variant="soft", radius="medium"),
        ),
    )


def _user_row(
    account: dict[str, Any],
    on_toggle: Callable,
    is_loading: bool | rx.Var[bool] = False,
) -> rx.Component:
    return rx.table.row(
        # User ID
        rx.table.cell(
            rx.text(account["display_id"], color="#6B7280", font_size="13px", font_family="monospace")
        ),
        # Name & Role
        rx.table.cell(
            rx.vstack(
                rx.text(
                    account["full_name"],
                    font_weight="600",
                    font_size="14px",
                    color="#111827", # High contrast dark color
                ),
                _role_badge(account["role_label"]),
                align="start",
                spacing="1",
            )
        ),
        # Department
        rx.table.cell(
            rx.text(account["department"], color="#4B5563", font_size="13px")
        ),
        # Email
        rx.table.cell(
            rx.text(account["email"], color="#4B5563", font_size="13px", font_family="monospace")
        ),
        # Active Toggle
        rx.table.cell(
            rx.switch(
                checked=account["is_active"].to(bool),
                color_scheme="jade",
                size="2",
                disabled=is_loading,
                # Passes the display_id and the new toggle boolean directly to State
                on_change=lambda checked: on_toggle(account["display_id"], checked),
            )
        ),
        align="center",
        border_bottom="1px solid #F3F4F6",
        _hover={"bg": "#F9FAFB"}, # Soft hover effect
    )


def admin_user_table(
    users: list[dict[str, Any]],
    on_toggle: Callable,
    is_loading: bool | rx.Var[bool] = False,
) -> rx.Component:
    return rx.box(
        rx.vstack(
            rx.vstack(
                rx.heading("User Directory Management", size="5", color="#111827", font_weight="700"),
                rx.hstack(
                    rx.text("All Accounts: ", color="#6B7280", font_size="13px"),
                    rx.text(users.length(), color="#6B7280", font_size="13px", font_weight="600"),
                    rx.text(" registered", color="#6B7280", font_size="13px"),
                    spacing="1"
                ),
                align="start",
                spacing="1",
                padding_bottom="15px",
            ),
            
            rx.table.root(
                rx.table.header(
                    rx.table.row(
                        rx.table.column_header_cell("USER ID", color="#6B7280", font_size="11px", font_weight="600"),
                        rx.table.column_header_cell("NAME & ROLE", color="#6B7280", font_size="11px", font_weight="600"),
                        rx.table.column_header_cell("DEPARTMENT", color="#6B7280", font_size="11px", font_weight="600"),
                        rx.table.column_header_cell("EMAIL ACCOUNT", color="#6B7280", font_size="11px", font_weight="600"),
                        rx.table.column_header_cell("ACTIVE", color="#6B7280", font_size="11px", font_weight="600"),
                        bg="#F9FAFB", # Light gray header background for contrast
                    )
                ),
                rx.table.body(
                    rx.foreach(
                        users,
                        lambda account: _user_row(
                            account,
                            on_toggle,
                            is_loading,
                        ),
                    )
                ),
                width="100%",
                variant="ghost", # Removes the default surface that caused invisible text
                size="2",
            ),
            width="100%",
            spacing="4",
        ),
        width="100%",
        padding="24px",
        background="#FFFFFF",
        border_radius="16px",
        border="1px solid #E5E7EB",
        box_shadow="0 4px 6px -1px rgba(0, 0, 0, 0.05)",
    )