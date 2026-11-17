from models.linked_stack import LinkedStack


class Navigator:
    """Screen history for the back button, kept on a stack.

    navigate() pushes the screen being left; back() pops it. The most recent
    screen is always the one to return to, which is exactly LIFO.
    """

    def __init__(self, start: str):
        self.current = start
        self._history = LinkedStack()

    def navigate(self, screen: str) -> None:
        if screen == self.current:
            return
        self._history.push(self.current)
        self.current = screen

    def back(self) -> str | None:
        """Returns to the previous screen, or None when already at the root."""
        if self._history.is_empty():
            return None
        self.current = self._history.pop()
        return self.current

    def can_go_back(self) -> bool:
        return not self._history.is_empty()

    def reset(self, screen: str) -> None:
        """Starts a fresh history, e.g. after switching profile."""
        self.current = screen
        self._history = LinkedStack()
