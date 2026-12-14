import time
import mido

class MidiRecorder:
    def __init__(self):
        self.is_recording = False
        self.messages = []  # (temps_relatif, message)
        self.start_time = 0
        self.active_notes = {}  # note -> (start, velocity)

    def start(self):
        self.messages = []
        self.active_notes = {}
        self.start_time = time.time()
        self.is_recording = True

    def stop(self):
        self.is_recording = False
        return self.messages

    def add_message(self, msg):
        if not self.is_recording:
            return None

        now = time.time() - self.start_time
        self.messages.append((now, msg))

        # Pour l'affichage : on suit les notes
        if msg.type == 'note_on' and msg.velocity > 0:
            self.active_notes[msg.note] = (now, msg.velocity)
            return ('on', msg.note, msg.velocity, now)
        elif msg.type == 'note_off' or (msg.type == 'note_on' and msg.velocity == 0):
            if msg.note in self.active_notes:
                start, vel = self.active_notes.pop(msg.note)
                duration = now - start
                return ('off', msg.note, vel, start, duration)
        return None

    def save_mid(self, filepath, ticks_per_beat=480, tempo=500000):
        """Exporte en .mid"""
        mid = mido.MidiFile(type=1, ticks_per_beat=ticks_per_beat)
        track = mido.MidiTrack()
        mid.tracks.append(track)
        track.append(mido.MetaMessage('set_tempo', tempo=tempo, time=0))

        # On trie par temps et on convertit en delta time
        events = []
        for abs_time, msg in self.messages:
            if msg.type in ('note_on', 'note_off'):
                events.append((abs_time, msg))
        events.sort(key=lambda x: x[0])

        last_time = 0
        for abs_time, msg in events:
            # 1 sec = 1 beat à 120 BPM par défaut
            delta_ticks = int((abs_time - last_time) * 2 * ticks_per_beat)
            last_time = abs_time
            new_msg = msg.copy(time=delta_ticks)
            track.append(new_msg)

        track.append(mido.MetaMessage('end_of_track', time=0))
        mid.save(filepath)
        return True