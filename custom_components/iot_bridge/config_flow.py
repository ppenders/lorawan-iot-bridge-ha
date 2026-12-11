import re
import uuid
import voluptuous as vol
from homeassistant import config_entries

class Flow(config_entries.ConfigFlow, domain="iot_bridge"):
    VERSION = 1
    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                user_input['application_id'] = str(uuid.UUID(user_input['application_id']))
                user_input['dev_eui'] = user_input['dev_eui'].lower().strip()
                if not re.fullmatch(r'[0-9a-f]{16}', user_input['dev_eui']):
                    raise ValueError()
            except ValueError:
                errors['base'] = 'invalid_input'
            else:
                await self.async_set_unique_id(user_input['dev_eui'])
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title=user_input['name'], data=user_input)
        return self.async_show_form(step_id='user', data_schema=vol.Schema({vol.Required('name',default='H34'):str,vol.Required('application_id'):str,vol.Required('dev_eui'):str}),errors=errors)
