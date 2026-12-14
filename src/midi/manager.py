import mido

class MidiManager:
    def __init__(self):
        self.input_port = None
        self.callback = None

    def list_inputs(self):
        """Retourne la liste des claviers MIDI branchés."""
        try:
            return mido.get_input_names()
        except Exception:
            return []

    def open(self, port_name):
        self.close()
        self.input_port = mido.open_input(port_name, callback=self._on_message)
        return True

    def close(self):
        if self.input_port:
            self.input_port.close()
            self.input_port = None

    def _on_message(self, msg):
        if self.callback:
            self.callback(msg)

    def set_callback(self, callback):
        self.callback = callback