import pygame as pg

SFX_VOLUME = 0.2
AMBIENT_VOLUME = 0.2
MUSIC_VOLUME = 0.2

REGION_AUDIO = {
    "outdoor": {
        "ambience": "audio/ambience/outdoor.ogg",
        "music": None,
    },
}


class AudioManager:
    def __init__(self, assets):
        self.assets = assets

        self.current_region = None
        self.ambient_sound = None
        self.ambient_channel = pg.mixer.Channel(1)
        self.ambient_paused = False

        self.footstep = pg.mixer.Sound(
            str(assets / "audio" / "sfx" / "footstep.wav")
        )
        self.footstep.set_volume(SFX_VOLUME)
        self.footstep_channel = None

        self.item_pickup = pg.mixer.Sound(
            str(assets / "audio" / "sfx" / "item_pickup.wav")
        )
        self.item_pickup.set_volume(SFX_VOLUME)

        self.menu_open = pg.mixer.Sound(
            str(assets / "audio" / "sfx" / "menu_open.wav")
        )
        self.menu_open.set_volume(SFX_VOLUME)

        self.item_drop = pg.mixer.Sound(
            str(assets / "audio" / "sfx" / "item_drop.wav")
        )
        self.item_drop.set_volume(SFX_VOLUME)

        self.save_game_sound = pg.mixer.Sound(
            str(assets / "audio" / "sfx" / "save_game.wav")
        )
        self.save_game_sound.set_volume(SFX_VOLUME)

        self.room_swoosh = pg.mixer.Sound(
            str(assets / "audio" / "sfx" / "swoosh.wav")
        )
        self.room_swoosh.set_volume(SFX_VOLUME)

        self.blip = pg.mixer.Sound(
            str(assets / "audio" / "sfx" / "blip.wav")
        )
        self.blip.set_volume(SFX_VOLUME)

    def start_footsteps(self):
        if (
            self.footstep_channel is None
            or not self.footstep_channel.get_busy()
        ):
            self.footstep_channel = self.footstep.play(loops=-1)

    def stop_footsteps(self):
        if self.footstep_channel is not None:
            self.footstep_channel.stop()
            self.footstep_channel = None

    def play_item_pickup(self):
        self.item_pickup.play()

    def play_item_drop(self):
        self.item_drop.play()

    def enter_region(self, region_id):
        if region_id == self.current_region:
            return

        self.current_region = region_id
        region_audio = REGION_AUDIO[region_id]

        self.ambient_channel.stop()
        pg.mixer.music.stop()

        ambient_path = self.assets / region_audio["ambience"]
        self.ambient_sound = pg.mixer.Sound(str(ambient_path))
        self.ambient_sound.set_volume(AMBIENT_VOLUME)
        self.ambient_channel.play(self.ambient_sound, loops=-1)

        music_file = region_audio.get("music")

        if music_file is not None:
            music_path = self.assets / region_audio["music"]
            pg.mixer.music.load(str(music_path))
            pg.mixer.music.set_volume(MUSIC_VOLUME)
            pg.mixer.music.play(-1)

        if self.ambient_paused:
            self.ambient_channel.pause()
            pg.mixer.music.pause()

    def play_room_swoosh(self):
        self.room_swoosh.play()

    def pause_ambient(self):
        if self.ambient_paused:
            return

        self.ambient_paused = True
        self.ambient_channel.pause()
        pg.mixer.music.pause()

    def resume_ambient(self):
        if not self.ambient_paused:
            return

        self.ambient_paused = False
        self.ambient_channel.unpause()
        pg.mixer.music.unpause()

    def play_menu_open(self):
        self.menu_open.play()

    def play_blip(self):
        self.blip.play()

    def play_save_game(self):
        self.save_game_sound.play()