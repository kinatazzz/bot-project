class UserData:
    def __init__(self, unique_id, username=None, first_name=None, last_name=None):
        """USER PERSONAL INFO"""
        self.id = unique_id
        self.username = username
        self.first_name = first_name
        self.last_name = last_name

        self.is_gif_requested = False
        self.is_weather_requested = False
