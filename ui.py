import pygame as pg
from pathlib import Path

STANDARD_FONT_FILE = Path(__file__).resolve().parent / "assets" / "fonts" / "Ithaca.ttf"

def standard_font(size):
    return pg.font.Font(STANDARD_FONT_FILE, size)


def draw_modal_panel(screen, size=(760, 400), color="black"):
    overlay = pg.Surface(screen.get_size(), pg.SRCALPHA)
    overlay.fill((0, 0, 0, 170))
    screen.blit(overlay, (0, 0))

    panel = pg.Rect(0, 0, *size)
    panel.center = screen.get_rect().center
    pg.draw.rect(screen, color, panel)
    pg.draw.rect(screen, "white", panel, 2)
    return panel


class Menu:
    def __init__(self):
        self.options = ["Resume", "Save Game", "Controls", "Quit"]
        self.selected = 0
        self.font = standard_font(36)

    def handle_event(self, event):
        if event.type != pg.KEYDOWN:
            return None

        if event.key == pg.K_UP:
            self.selected = (self.selected - 1) % len(self.options)

        elif event.key == pg.K_DOWN:
            self.selected = (self.selected + 1) % len(self.options)

        elif event.key == pg.K_RETURN:
            return self.options[self.selected]

        return None

    def draw(self, screen):
        overlay = pg.Surface(screen.get_size(), pg.SRCALPHA)
        overlay.fill((0, 0, 0, 160))
        screen.blit(overlay, (0, 0))

        panel = pg.Rect(0, 0, 360, 280)
        panel.center = screen.get_rect().center
        pg.draw.rect(screen, "gray", panel)

        for i, option in enumerate(self.options):
            color = "green" if i == self.selected else "white"
            text = self.font.render(option, True, color)
            screen.blit(text, (panel.x + 35, panel.y + 25 + i * 55))


class UIManager:
    def __init__(self):
        self.active_screen = None

    @property
    def blocks_gameplay(self):
        return self.active_screen is not None

    def handle_events(self, event):
        if event.type == pg.KEYDOWN and event.key == pg.K_ESCAPE:
            if self.active_screen is None:
                self.active_screen = Menu()
            elif isinstance(self.active_screen, ControlsScreen):
                self.active_screen = Menu()
            else:
                self.active_screen = None
            return None

        if self.active_screen is None:
            return None

        action = self.active_screen.handle_event(event)

        if action == "Resume":
            self.active_screen = None

        elif action == "Controls":
            self.active_screen = ControlsScreen()

        elif action == "Back":
            self.active_screen = Menu()

        return action

    def draw(self, screen):
        if self.active_screen is not None:
            self.active_screen.draw(screen)


class InventoryScreen:
    def __init__(self, player):
        self.player = player
        self.selected = 0
        self.scroll_offset = 0
        self.action_options = ["Use", "Drop"]
        self.action_menu_open = False
        self.selected_action = 0
        self.font = standard_font(32)
        self.title_font = standard_font(48)
        self.hint_font = standard_font(24)
        self.message = None

    def handle_event(self, event):
        if event.type != pg.KEYDOWN:
            return None

        if self.message is not None:
            if event.key == pg.K_RETURN:
                self.message = None
            return None

        if event.key == pg.K_e:
            return "Resume"

        inventory = self.player.inventory
        if not inventory:
            self.selected = 0
            return None

        if self.action_menu_open:
            if event.key == pg.K_LEFT:
                self.selected_action = (
                    self.selected_action - 1
                ) % len(self.action_options) # use

            elif event.key == pg.K_RIGHT:
                self.selected_action = (
                    self.selected_action + 1
                ) % len(self.action_options)  # drop

            elif event.key == pg.K_RETURN:
                action = self.action_options[self.selected_action]
                self.action_menu_open = False

                item = inventory[self.selected]
                effect = item.get("use_effect", {})

                if action == "Use" and effect.get("type") == "message":
                    self.message = effect.get("text", "")
                    return None

                return action, self.selected

            return None

        if event.key == pg.K_UP:
            self.selected = (self.selected - 1) % len(inventory)

        elif event.key == pg.K_DOWN:
            self.selected = (self.selected + 1) % len(inventory)

        elif event.key == pg.K_RETURN:
            self.action_menu_open = True
            self.selected_action = 0

        return None

    def draw(self, screen):
        if self.message is not None:
            dialog = draw_modal_panel(screen, (620, 170), "black")

            message_text = self.font.render(self.message, True, "white")
            message_rect = message_text.get_rect(
                center=(dialog.centerx, dialog.centery - 15)
            )
            screen.blit(message_text, message_rect)

            hint = self.hint_font.render("Press Enter to close", True, "gray")
            hint_rect = hint.get_rect(
                center=(dialog.centerx, dialog.bottom - 30)
            )
            screen.blit(hint, hint_rect)
            return

        panel = draw_modal_panel(screen)

        #draw the title
        title = self.title_font.render("Inventory", True, "white")
        screen.blit(title, (panel.x + 24, panel.y + 18))

        inventory = self.player.inventory

        #handle empty inventory before selecting item
        if not inventory:
            message = self.font.render("Your inventory is empty.", True, "white")
            screen.blit(message, (panel.x + 24, panel.y + 90))
            return

        #keep the selection index valid
        self.selected %= len(inventory)

        #draw the item list on the left
        list_x = panel.x + 24
        list_y = panel.y + 85
        row_height = 42

        visible_rows = max(1, (panel.bottom - 60 - list_y) // row_height)

        if self.selected < self.scroll_offset:
            self.scroll_offset = self.selected
        elif self.selected >= self.scroll_offset + visible_rows:
            self.scroll_offset = self.selected - visible_rows + 1

        last_visible = min(self.scroll_offset + visible_rows, len(inventory))

        for row, index in enumerate(range(self.scroll_offset, last_visible)):
            item = inventory[index]
            row_y = list_y + row * row_height

            if index == self.selected:
                pg.draw.rect(
                    screen,
                    "green",
                    (list_x, row_y, 300, row_height - 4),
                )

            name = item.get("name", "Unknown item")
            text = self.font.render(name, True, "white")
            screen.blit(text, (list_x + 8, row_y + 5))

        # insert circle indicators
        indicator_x = list_x + 323

        if self.scroll_offset > 0:
            pg.draw.circle(screen, "gray", (indicator_x, list_y + 12), 5)

        if last_visible < len(inventory):
            indicator_y = list_y + visible_rows * row_height - 12
            pg.draw.circle(screen, "gray", (indicator_x, indicator_y), 5)

        #draw the selected item's description
        selected_item = inventory[self.selected]
        detail_x = panel.x + 370
        detail_y = panel.y + 95

        name = self.title_font.render(
            selected_item.get("name", "Unknown item"), True, "white")
        screen.blit(name, (detail_x, detail_y))

        #write description in text
        description = selected_item.get("description", "No description.")
        words = description.split()
        lines = []
        line = ""

        for word in words:
            test_line = f"{line} {word}".strip()

            if self.font.size(test_line)[0] > 330 and line:
                lines.append(line)
                line = word
            else:
                line = test_line

        if line:
            lines.append(line)

        for index, line in enumerate(lines):
            text = self.font.render(line, True, "white")
            screen.blit(text, (detail_x, detail_y + 60 + index * 34))

        if self.action_menu_open:
            use_color = "green" if self.selected_action == 0 else "white"
            drop_color = "green" if self.selected_action == 1 else "white"

            use_text = self.font.render("Use", True, use_color)
            drop_text = self.font.render("Drop", True, drop_color)

            screen.blit(use_text, (panel.x + 24, panel.bottom - 50))
            screen.blit(drop_text, (panel.right - 24 - drop_text.get_width(), panel.bottom - 50))


class ControlsScreen:
    def __init__(self):
        self.font = standard_font(32)
        self.title_font = standard_font(48)
        self.footer_font = standard_font(24)

    def handle_event(self, event):
        if event.type == pg.KEYDOWN and event.key == pg.K_RETURN:
            return "Back"
        return None

    def draw(self, screen):
        panel = draw_modal_panel(screen)

        title = self.title_font.render("Controls", True, "white")
        screen.blit(title, (panel.x + 24, panel.y + 18))

        controls = [
            ("WASD", "Walk around"),
            ("E", "Inventory"),
            ("ARROW KEYS", "Navigate HUD's"),
            ("ENTER", "Select"),
            ("ESC", "Open or close menu"),
            ("H", "Toggle hitboxes"),
        ]

        for index, (keys, action) in enumerate(controls):
            y = panel.y + 92 + index * 42
            screen.blit(self.font.render(keys, True, "white"), (panel.x + 32, y))
            screen.blit(self.font.render(action, True, "white"), (panel.x + 240, y))

        footer = self.footer_font.render("Press Enter to return", True, "gray")
        footer_rect = footer.get_rect(midbottom=(panel.centerx, panel.bottom - 24))
        screen.blit(footer, footer_rect)
