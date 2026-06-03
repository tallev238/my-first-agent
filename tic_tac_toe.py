import tkinter as tk
from tkinter import messagebox

class TicTacToe:
    def __init__(self, root):
        self.root = root
        self.root.title("Tic-Tac-Toe — X vs O")
        self.root.resizable(False, False)
        self.current_player = "X"
        self.board = [""] * 9
        self.game_over = False
        self._build_ui()

    def _build_ui(self):
        self.status_label = tk.Label(
            self.root,
            text="Player X's turn",
            font=("Arial", 16, "bold"),
            pady=10
        )
        self.status_label.pack()

        grid_frame = tk.Frame(self.root, bg="#2c2c2c", padx=5, pady=5)
        grid_frame.pack()

        self.buttons = []
        for i in range(9):
            btn = tk.Button(
                grid_frame,
                text="",
                font=("Arial", 36, "bold"),
                width=3,
                height=1,
                bg="#f0f0f0",
                activebackground="#dcdcdc",
                relief="flat",
                cursor="hand2",
                command=lambda idx=i: self._on_click(idx)
            )
            btn.grid(row=i // 3, col=i % 3, padx=4, pady=4)
            self.buttons.append(btn)

        reset_btn = tk.Button(
            self.root,
            text="New Game",
            font=("Arial", 13),
            bg="#4a90d9",
            fg="white",
            activebackground="#357abd",
            relief="flat",
            padx=12,
            pady=6,
            cursor="hand2",
            command=self._reset
        )
        reset_btn.pack(pady=10)

    def _on_click(self, idx):
        if self.game_over or self.board[idx]:
            return

        self.board[idx] = self.current_player
        color = "#e74c3c" if self.current_player == "X" else "#2980b9"
        self.buttons[idx].config(text=self.current_player, fg=color, bg="#e8e8e8")

        winner = self._check_winner()
        if winner:
            self._highlight_winner(winner)
            self.status_label.config(text=f"Player {self.current_player} wins! 🎉")
            self.game_over = True
            messagebox.showinfo("Game Over", f"Player {self.current_player} wins!")
        elif "" not in self.board:
            self.status_label.config(text="It's a draw! 🤝")
            self.game_over = True
            messagebox.showinfo("Game Over", "It's a draw!")
        else:
            self.current_player = "O" if self.current_player == "X" else "X"
            self.status_label.config(text=f"Player {self.current_player}'s turn")

    def _check_winner(self):
        wins = [
            (0, 1, 2), (3, 4, 5), (6, 7, 8),  # rows
            (0, 3, 6), (1, 4, 7), (2, 5, 8),  # cols
            (0, 4, 8), (2, 4, 6),              # diagonals
        ]
        for combo in wins:
            a, b, c = combo
            if self.board[a] and self.board[a] == self.board[b] == self.board[c]:
                return combo
        return None

    def _highlight_winner(self, combo):
        for idx in combo:
            self.buttons[idx].config(bg="#2ecc71", fg="white")

    def _reset(self):
        self.board = [""] * 9
        self.current_player = "X"
        self.game_over = False
        self.status_label.config(text="Player X's turn")
        for btn in self.buttons:
            btn.config(text="", bg="#f0f0f0", fg="black")


if __name__ == "__main__":
    root = tk.Tk()
    TicTacToe(root)
    root.mainloop()
