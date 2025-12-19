from PyQt6.QtCore import Qt
import sys
import random
import re
from PyQt6.QtWidgets import (
    QListWidget, QListWidgetItem, QStackedWidget,
  QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTabWidget, QLabel, QComboBox, QPushButton, QTableWidget,
    QTableWidgetItem, QHeaderView, QLineEdit, QSpinBox, QInputDialog,
    QMessageBox, QDialog, QGroupBox, QTextEdit, QFileDialog
)
from PyQt6 import QtGui

# ------------------ NOTES/JOURNAL ------------------
class NotesJournal(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout()

        self.text_area = QTextEdit()
        self.text_area.setPlaceholderText("Write your session notes or journal entries here...")
        layout.addWidget(self.text_area)

        btn_layout = QHBoxLayout()
        self.save_button = QPushButton("Save Notes")
        self.save_button.clicked.connect(self.save_notes)
        self.load_button = QPushButton("Load Notes")
        self.load_button.clicked.connect(self.load_notes)
        btn_layout.addWidget(self.save_button)
        btn_layout.addWidget(self.load_button)

        layout.addLayout(btn_layout)
        self.setLayout(layout)

    def save_notes(self):
        path, _ = QFileDialog.getSaveFileName(self, "Save Notes", "", "Text Files (*.txt)")
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(self.text_area.toPlainText())

    def load_notes(self):
        path, _ = QFileDialog.getOpenFileName(self, "Load Notes", "", "Text Files (*.txt)")
        if path:
            with open(path, "r", encoding="utf-8") as f:
                self.text_area.setText(f.read())


# ------------------ DEATH SAVE DIALOG ------------------
class DeathSaveDialog(QDialog):
    def __init__(self, parent, combatant):
        super().__init__(parent)
        self.setWindowTitle(f"{combatant['name']} - Death Saves")
        self.combatant = combatant

        layout = QVBoxLayout()
        self.status = QLabel()
        self.success_label = QLabel()
        self.failure_label = QLabel()
        self.roll_button = QPushButton("Roll Death Save")
        self.roll_button.clicked.connect(self.roll_death_save)

        layout.addWidget(self.status)
        layout.addWidget(self.success_label)
        layout.addWidget(self.failure_label)
        layout.addWidget(self.roll_button)
        self.setLayout(layout)
        self.update_display()

    def update_display(self):
        s = self.combatant.get("death_successes", 0)
        f = self.combatant.get("death_failures", 0)
        self.success_label.setText(f"Successes: {s}")
        self.failure_label.setText(f"Failures: {f}")
        if s >= 3:
            self.status.setText("Stabilized (Unconscious)")
            self.roll_button.setDisabled(True)
        elif f >= 3:
            self.status.setText("Dead")
            self.roll_button.setDisabled(True)
        else:
            self.status.setText("Rolling...")

    def roll_death_save(self):
        roll = random.randint(1, 20)
        QMessageBox.information(self, "Death Save Roll", f"Rolled a {roll}")
        if roll >= 10:
            self.combatant["death_successes"] = self.combatant.get("death_successes", 0) + 1
        else:
            self.combatant["death_failures"] = self.combatant.get("death_failures", 0) + 1

        if self.combatant["death_successes"] >= 3:
            self.combatant["conditions"] = self._add_condition("Unconscious")
        elif self.combatant["death_failures"] >= 3:
            self.combatant["conditions"] = self._add_condition("Dead")
        self.update_display()

    def _add_condition(self, new: str) -> str:
        current = self.combatant.get("conditions", "")
        existing = [c.strip() for c in current.split(",") if c.strip()]
        if new not in existing:
            existing.append(new)
        return ", ".join(existing)

# ------------------ INITIATIVE TRACKER ------------------
class InitiativeTracker(QWidget):
    def __init__(self):
        super().__init__()
        self.combatants = []
        self.current_turn = 0
        self.round = 1
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Name", "Initiative", "HP", "Conditions"])
        layout.addWidget(self.table)

        form_layout = QHBoxLayout()
        self.name_input = QLineEdit()
        self.initiative_input = QSpinBox()
        self.initiative_input.setRange(0, 30)
        self.hp_input = QSpinBox()
        self.hp_input.setRange(0, 999)

        form_layout.addWidget(QLabel("Name:"))
        form_layout.addWidget(self.name_input)
        form_layout.addWidget(QLabel("Init:"))
        form_layout.addWidget(self.initiative_input)
        form_layout.addWidget(QLabel("HP:"))
        form_layout.addWidget(self.hp_input)

        add_button = QPushButton("Add")
        add_button.clicked.connect(self.add_combatant)
        form_layout.addWidget(add_button)
        layout.addLayout(form_layout)

        control_layout = QHBoxLayout()
        self.round_label = QLabel("Round: 1")
        control_layout.addWidget(self.round_label)

        self.next_turn_btn = QPushButton("Next Turn")
        self.next_turn_btn.clicked.connect(self.next_turn)
        control_layout.addWidget(self.next_turn_btn)

        self.remove_btn = QPushButton("Remove")
        self.remove_btn.clicked.connect(self.remove_selected)
        control_layout.addWidget(self.remove_btn)

        self.damage_btn = QPushButton("Damage")
        self.damage_btn.clicked.connect(lambda: self.modify_hp(heal=False))
        control_layout.addWidget(self.damage_btn)

        self.heal_btn = QPushButton("Heal")
        self.heal_btn.clicked.connect(lambda: self.modify_hp(heal=True))
        control_layout.addWidget(self.heal_btn)

        self.revive_btn = QPushButton("Revive (1 HP)")
        self.revive_btn.clicked.connect(self.revive_combatant)
        control_layout.addWidget(self.revive_btn)

        self.condition_btn = QPushButton("Add Condition")
        self.condition_btn.clicked.connect(self.add_condition)
        control_layout.addWidget(self.condition_btn)

        self.clear_condition_btn = QPushButton("Clear Conditions")
        self.clear_condition_btn.clicked.connect(self.clear_conditions)
        control_layout.addWidget(self.clear_condition_btn)

        self.death_save_btn = QPushButton("Death Save Tracker")
        self.death_save_btn.clicked.connect(self.open_death_saves)
        control_layout.addWidget(self.death_save_btn)

        layout.addLayout(control_layout)
        self.setLayout(layout)

    def add_combatant(self):
        name = self.name_input.text().strip()
        initiative = self.initiative_input.value()
        hp = self.hp_input.value()
        condition = "Unconscious" if hp == 0 else ""
        self.combatants.append({
            "name": name,
            "initiative": initiative,
            "hp": hp,
            "conditions": condition,
            "death_successes": 0,
            "death_failures": 0
        })
        self.combatants.sort(key=lambda c: c["initiative"], reverse=True)
        self.refresh_table()
        self.name_input.clear()

    def refresh_table(self):
        self.table.setRowCount(0)
        for index, c in enumerate(self.combatants):
            self.table.insertRow(index)
            items = [
                QTableWidgetItem(c["name"]),
                QTableWidgetItem(str(c["initiative"])),
                QTableWidgetItem(str(c["hp"])),
                QTableWidgetItem(c["conditions"])
            ]
            for col, item in enumerate(items):
                self.table.setItem(index, col, item)

    def next_turn(self):
        if not self.combatants:
            return
        self.current_turn = (self.current_turn + 1) % len(self.combatants)
        self.round_label.setText(f"Round: {self.round}")
        self.refresh_table()

    def remove_selected(self):
        row = self.table.currentRow()
        if 0 <= row < len(self.combatants):
            del self.combatants[row]
            self.refresh_table()

    def modify_hp(self, heal=True):
        row = self.table.currentRow()
        if 0 <= row < len(self.combatants):
            value, ok = QInputDialog.getInt(self, "Amount", "Enter amount:")
            if not ok: return
            c = self.combatants[row]
            c["hp"] = c["hp"] + value if heal else max(0, c["hp"] - value)
            self.refresh_table()

    def revive_combatant(self):
        row = self.table.currentRow()
        if 0 <= row < len(self.combatants):
            c = self.combatants[row]
            c["hp"] = 1
            c["death_successes"] = 0
            c["death_failures"] = 0
            self.refresh_table()

    def add_condition(self):
        row = self.table.currentRow()
        if 0 <= row < len(self.combatants):
            text, ok = QInputDialog.getText(self, "Condition", "Enter condition:")
            if ok:
                current = self.combatants[row]["conditions"]
                new = text.strip()
                if current:
                    self.combatants[row]["conditions"] = current + ", " + new
                else:
                    self.combatants[row]["conditions"] = new
                self.refresh_table()

    def clear_conditions(self):
        row = self.table.currentRow()
        if 0 <= row < len(self.combatants):
            self.combatants[row]["conditions"] = ""
            self.refresh_table()

    def open_death_saves(self):
        row = self.table.currentRow()
        if 0 <= row < len(self.combatants):
            c = self.combatants[row]
            dlg = DeathSaveDialog(self, c)
            dlg.exec()
            self.refresh_table()

# ------------------ NPC GENERATOR ------------------
class NPCGenerator(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout()

        self.race_combo = QComboBox()
        self.gender_combo = QComboBox()
        self.race_combo.addItems(["Human", "Elf", "Dwarf", "Orc", "Halfling", "Gnome", "Tiefling", "Dragonborn"])
        self.gender_combo.addItems(["Male", "Female"])
        self.generate_button = QPushButton("Generate NPC")

        controls = QHBoxLayout()
        controls.addWidget(QLabel("Race:"))
        controls.addWidget(self.race_combo)
        controls.addWidget(QLabel("Gender:"))
        controls.addWidget(self.gender_combo)
        controls.addWidget(self.generate_button)

        self.table = QTableWidget(0, 9)
        self.table.setHorizontalHeaderLabels([
            "Name", "Race", "Gender", "Alignment", "Personality",
            "Flaw", "Quirk", "Motivation", "Secret"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

        layout.addLayout(controls)
        layout.addWidget(self.table)
        self.setLayout(layout)

        self.generate_button.clicked.connect(self.generate_npc)

        self.names = self.generate_name_list()
        self.alignments = [
            "Lawful Good", "Neutral Good", "Chaotic Good",
            "Lawful Neutral", "True Neutral", "Chaotic Neutral",
            "Lawful Evil", "Neutral Evil", "Chaotic Evil", 
            "Good", "Evil"
        ]
        self.personalities = ["Cheerful", "Grumpy", "Quiet", "Proud", "Cautious", "Ambitious", "Stoic"]
        self.flaws = ["Greedy", "Cowardly", "Hot-headed", "Naive", "Paranoid", "Vain"]
        self.quirks = ["Talks to self", "Collects feathers", "Hums constantly", "Obsessed with time", "Rhymes when nervous", "Is an adrenaline junkie",  "Loves to talk about what they've accomplished",  "Is extremely enthusiastic",  "Is extroverted or introverted",  "Makes impulsive decisions", "Judges other people too quickly", "Needs the approval of others", "Is obsessed with their own personal hygiene", "Trusts people too often", "Is a perfectionist", "Over plans", "Always looking for new adventures", "Doesn't like change", "Is suspicious of other people", "Takes credit for other people's work", "Likes to one-up people", "Roots for the underdog", "Very reactive and emotional", "Take things too personally", "Is a lovable teddy bear", "Argues a lot for no reason", "Prefers to go without a plan", "Doesn't like to touch people", "Control freak", "Never admits when they're wrong", "Can't tell a lie even to save their own life", "Is always patient", "Has a unique sense of humor", "Frequently complains", "Will do anything for friends or family", "Always cautious and careful", "Sleeps all the time", "Has a horrible or perfect sense of direction", "Loves to be the best at everything", "Overly humble", "Overly emotional in many situations", "Is always dating new people", "Is obsessed with the latest in pop culture", "Doesn't like to talk about their past", "Is obsessed with one particular thing or hobby", "Keeps to themselves for the most part.", "Is very forgetful and doesn't like to be reminded of things from the past", "Likes to sit facing or turned away from the door", "Bites their lip a lot", "Is a chain smoker", "Likes to chew twigs", "Clears their throat frequently", "Likes to flip their hair", "Jingles keys", "Has a loud laugh",  "Licks Their Lips A Lot", "Likes to hum", "Likes to move when talking", "Makes a lot of hand gestures when talking", "Paces a lot when thinking", "Prefers to sit at the end of a row", "Sniffs or scoffs a lot", "Snorts when laughing", "Taps or strokes their chin or nose when thinking",  "Taps their fingernails on a hard surface", "Giggles frequently", "Uses air quotes when talking", "Has a distinctive laugh",  "Whistles a lot", "Rolls their eyes a lot.",  "Has made up words for common items", "Twitches often, particularly when nervous"
]
        self.motivations = ["Revenge", "Redemption", "Wealth", "Power", "Love", "Escape"]
        self.secrets = [
            "Is a fugitive", "Knows a royal secret", "Made a pact with a demon", "Was once undead",
            "Is spying for someone", "Killed their master", "Hiding a cursed object"
        ]

    def generate_npc(self):
        race = self.race_combo.currentText()
        gender = self.gender_combo.currentText()
        try:
            name = random.choice(self.names[race][gender])
        except KeyError:
            name = "Unknown"
        alignment = random.choice(self.alignments)
        personality = random.choice(self.personalities)
        flaw = random.choice(self.flaws)
        quirk = random.choice(self.quirks)
        motivation = random.choice(self.motivations)
        secret = random.choice(self.secrets)

        row = self.table.rowCount()
        self.table.insertRow(row)
        self.table.setItem(row, 0, QTableWidgetItem(name))
        self.table.setItem(row, 1, QTableWidgetItem(race))
        self.table.setItem(row, 2, QTableWidgetItem(gender))
        self.table.setItem(row, 3, QTableWidgetItem(alignment))
        self.table.setItem(row, 4, QTableWidgetItem(personality))
        self.table.setItem(row, 5, QTableWidgetItem(flaw))
        self.table.setItem(row, 6, QTableWidgetItem(quirk))
        self.table.setItem(row, 7, QTableWidgetItem(motivation))
        self.table.setItem(row, 8, QTableWidgetItem(secret))

    def generate_name_list(self):
        return {
            "Human": {
                "Male": ["Alric", "Thoren", "Darius", "Kael", "Godric", "Cedric", "Garron", "Eldric", "Jareth", "Roderic",
                          "Lucan", "Corwin", "Malric", "Hadrian", "Taren", "Varek", "Brynden", "Leoric", "Cassian", "Rowan",
                          "Soren", "Darian", "Vaelen", "Ronan", "Edran", "Drystan", "Galen", "Fenric", "Orren", "Kaldrin",
                          "Jorund", "Alistair", "Elandor", "Tyric", "Merek", "Ardan", "Bastian", "Raegar", "Sorin", "Keldor",
                          "Thelric", "Orien", "Halric", "Tavien", "Garric", "Thalian", "Valric", "Edric", "Marrek", "Caelum"] * 2,
                "Female": ["Elira", "Seraphine", "Caelyn", "Isolde", "Nyssa", "Mireille", "Anora", "Alira", "Thalessa", "Liora",
                            "Eryndra", "Maelis", "Rowena", "Saela", "Calista", "Ysolde", "Sylara", "Evayne", "Aralyn", "Neris",
                            "Lysara", "Aveline", "Miren", "Thandia", "Vaelora", "Ilena", "Cerys", "Elowen", "Kaela", "Zenira",
                            "Amaris", "Lysette", "Brielle", "Talindra", "Vessira", "Isara", "Delyth", "Shyra", "Olira", "Fayeth",
                            "Renira", "Elsinne", "Orielle", "Neryssa", "Galenia", "Evania", "Maevra", "Sariel", "Naeryn"] * 2
            },
            "Elf": {
                "Male": ["Aelar", "Theron", "Kael", "Faelar", "Thamior", "Erevan", "Aerdeth", "Soveliss", "Varis", "Galinndan"] * 10,
                "Female": ["Aerin", "Lirael", "Shalana", "Keyleth", "Meriele", "Naivara", "Leshanna", "Adrie", "Thia", "Aelene"] * 10
            },
            "Dwarf": {
                "Male": ["Thrain", "Borin", "Durgan", "Kargan", "Grimbold", "Dain", "Harbek", "Brokk", "Fundin", "Varric"] * 10,
                "Female": ["Brynja", "Dagna", "Thorga", "Sigrun", "Helga", "Vala", "Freyda", "Katla", "Agna", "Gudrun"] * 10
            },
            "Orc": {
                "Male": ["Gromm", "Thok", "Ruzgar", "Drog", "Karg", "Urgoth", "Brakka", "Varnok", "Gorruk", "Krag"] * 10,
                "Female": ["Grishna", "Varka", "Drezza", "Mograh", "Thura", "Kraska", "Urzula", "Ragha", "Zhura", "Brona"] * 10
            },
            "Halfling": {
                "Male": ["Alton", "Merric", "Tobin", "Wilric", "Finnan", "Milo", "Roscoe", "Pippin", "Dillo", "Samlen"] * 10,
                "Female": ["Marigold", "Tansy", "Cora", "Eppie", "Elba", "Lidda", "Belba", "Roselle", "Verna", "Wella"] * 10
            },
            "Gnome": {
                "Male": ["Fizwick", "Tink", "Boddynock", "Whizzle", "Nackle", "Bramblepin", "Zinwin", "Carnozzle", "Tindle", "Voddick"] * 10,
                "Female": ["Tana", "Zanna", "Nyxie", "Quilla", "Dapple", "Bimpnottin", "Wizzletha", "Pibbi", "Gelba", "Nixie"] * 10
            },
            "Tiefling": {
                "Male": ["Azael", "Zepar", "Malzahar", "Varek", "Kairon", "Zherxus", "Raziel", "Belmorran", "Thamior", "Xaldrith"] * 10,
                "Female": ["Lillith", "Zephra", "Velastra", "Nyxira", "Rivenna", "Seraphyne", "Thaera", "Zareth", "Myzrith", "Shaelra"] * 10
            },
            "Dragonborn": {
                "Male": ["Arjhan", "Balasar", "Donaar", "Ghesh", "Heskan", "Kriv", "Medrash", "Nadarr", "Pandjed", "Patrin"] * 10,
                "Female": ["Akra", "Biri", "Daar", "Farideh", "Harann", "Flavilar", "Jheri", "Kava", "Korinn", "Mishann"] * 10
            }
        }

# ------------------ TOWN GENERATOR ------------------
class TownGenerator(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout()
        self.output = QLabel("")
        self.output.setWordWrap(True)

        self.button = QPushButton("Generate Town")
        self.button.clicked.connect(self.generate)

        layout.addWidget(self.button)
        layout.addWidget(self.output)
        self.setLayout(layout)

    def generate(self):
        name = random.choice(["Aldercrest", "Duskhollow", "Silverreach"])
        size = random.choice(["Hamlet", "Village", "City"])
        feature = random.choice(["haunted woods", "arcane tower", "massive bazaar"])
        self.output.setText(f"{name} - {size}, known for its {feature}")

# ------------------ DICE ROLLER ------------------
class DiceRoller(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout()

        input_layout = QHBoxLayout()
        self.roll_input = QLineEdit()
        self.roll_input.setPlaceholderText("e.g. 2d6+1d8+3")
        self.roll_button = QPushButton("Roll")
        self.roll_button.clicked.connect(self.roll_dice)
        input_layout.addWidget(QLabel("Roll Expression:"))
        input_layout.addWidget(self.roll_input)
        input_layout.addWidget(self.roll_button)

        self.result_label = QLabel("Result: ")
        self.result_label.setWordWrap(True)
        self.history = QTextEdit()
        self.history.setReadOnly(True)
        self.history.setMinimumHeight(200)

        layout.addLayout(input_layout)
        layout.addWidget(self.result_label)
        layout.addWidget(QLabel("History:"))
        layout.addWidget(self.history)
        self.setLayout(layout)

    def roll_dice(self):
        expression = self.roll_input.text().strip().lower()
        if not expression:
            return

        try:
            total, breakdown = self.parse_and_roll(expression)
            self.result_label.setText(f"Result: {total}\n{breakdown}")
            self.history.append(f"{expression} → {total}\n{breakdown}\n")
        except Exception as e:
            QMessageBox.warning(self, "Error", str(e))

    def parse_and_roll(self, expr):
        tokens = re.findall(r"[+-]?\d*d\d+|[+-]?\d+", expr)
        if not tokens:
            raise ValueError("Invalid roll expression.")

        total = 0
        details = []

        for token in tokens:
            sign = -1 if token.startswith('-') else 1
            token = token.lstrip('+-')

            if 'd' in token:
                parts = token.split('d')
                num = int(parts[0]) if parts[0] else 1
                sides = int(parts[1])
                rolls = [random.randint(1, sides) for _ in range(num)]
                subtotal = sum(rolls) * sign
                total += subtotal
                details.append(f"{sign * 1:+}{num}d{sides}: {rolls} → {subtotal}")
            else:
                mod = int(token) * sign
                total += mod
                details.append(f"{mod:+}")

        return total, "\n".join(details)

# ------------------ PLACEHOLDER TAB ------------------
def make_placeholder_tab(title: str) -> QWidget:
    widget = QWidget()
    layout = QVBoxLayout()
    label = QLabel(f"Coming Soon: {title}")
    label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    label.setStyleSheet("font-size: 18px; padding: 30px;")
    layout.addWidget(label)
    widget.setLayout(layout)
    return widget
    
    
class DungeonMasterToolkit(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Dungeon Master's Toolkit")
        self.setMinimumSize(900, 700)

        
        # Sidebar structure
        sidebar = QListWidget()
        sidebar.setFixedWidth(200)
        stack = QStackedWidget()

        panels = {
            "Initiative Tracker": InitiativeTracker(),
            "NPC Generator": NPCGenerator(),
            "Town Generator": TownGenerator(),
            "Dice Roller": DiceRoller(),
            "Journal": NotesJournal(),
        }

        for name, widget in panels.items():
            item = QListWidgetItem(name)
            sidebar.addItem(item)
            stack.addWidget(widget)

        sidebar.setCurrentRow(0)
        stack.setCurrentIndex(0)
        sidebar.currentRowChanged.connect(stack.setCurrentIndex)

        layout = QHBoxLayout()
        layout.addWidget(sidebar)
        layout.addWidget(stack)
        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)





if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = DungeonMasterToolkit()
    app.setStyleSheet('''
QWidget {
    background-color: #2e2e2e;
    color: #f0f0f0;
    font-family: Consolas, monospace;
    font-size: 13px;
}
QPushButton {
    background-color: #3c3c3c;
    border: 1px solid #666;
    padding: 6px 12px;
    border-radius: 4px;
}
QPushButton:hover {
    background-color: #505050;
}
QLineEdit, QSpinBox, QTextEdit, QComboBox {
    background-color: #444;
    border: 1px solid #666;
    color: #fff;
}
QHeaderView::section {
    background-color: #444;
    color: white;
    padding: 4px;
    border: 1px solid #666;
}
QTabWidget::pane {
    border-top: 2px solid #666;
}
''')
    window.show()
    sys.exit(app.exec())

