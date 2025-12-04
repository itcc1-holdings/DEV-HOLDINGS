from odoo import tools
from odoo.exceptions import ValidationError
from odoo import models, api, fields, _
try:
    from Crypto.Cipher import AES
except:
    from crypto.Cipher import AES
from hashlib import sha256, md5
from io import BytesIO
from odoo.tools import config
import random
import qrcode
import hmac
import base64, json, math


class SecurityHashData(models.Model):
    _name = 'security.hash.data'
    _description = 'Security Data'

    hashkey = fields.Char(index=True, required=True)
    common_key = fields.Char(required=True)
    res_model = fields.Char()
    res_id = fields.Integer()
    is_latest = fields.Boolean(default=True)
    encrypted_data = fields.Text()

    def _get_encrypt_key(self):
        security_encrypt_key = self.env['ir.config_parameter'].sudo().get_param('security_encrypt_key')
        if not security_encrypt_key:
            security_encrypt_key = config['admin_passwd']
        if not security_encrypt_key:
            raise ValidationError(_('Missing config encrypt key'))
        # Ensure security_encrypt_key as 32 bytes  length
        return md5(security_encrypt_key.encode('utf-8')).hexdigest()[:32]

    def _get_common_key(self):
        current_key = f'{self._uid} - {fields.Datetime.to_string(fields.Datetime.now())} - {random.randint(0, 100)}'
        return md5(current_key.encode('utf-8')).hexdigest()[:16]

    def _get_security_cipher(self, common_key=None):
        encryption_key = self._get_encrypt_key()
        if not common_key:
            common_key = self._get_common_key()
        return AES.new(encryption_key.encode("utf8"), AES.MODE_CBC, common_key.encode("utf8"))

    def _encrypt_with_common_cipher(self, cleartext, common_key=None):
        common_cipher = self._get_security_cipher(common_key)
        cleartext_length = len(cleartext)
        nearest_multiple_of_16 = 16 * math.ceil(cleartext_length/16)
        padded_cleartext = cleartext.rjust(nearest_multiple_of_16)
        raw_ciphertext = common_cipher.encrypt(padded_cleartext.encode("utf8"))
        return base64.b64encode(raw_ciphertext).decode('utf-8')

    def _decrypt_with_common_cipher(self, ciphertext, common_key):
        common_cipher = self._get_security_cipher(common_key)
        raw_ciphertext = base64.b64decode(ciphertext)
        decrypted_message_with_padding = common_cipher.decrypt(raw_ciphertext)
        return decrypted_message_with_padding.decode('utf-8').strip()

    def _encrypt_json_with_common_cipher(self, json_obj, common_key=None):
        json_string = json.dumps(json_obj)
        return self._encrypt_with_common_cipher(json_string, common_key)

    def _decrypt_json_with_common_cipher(self, json_ciphertext, common_key):
        json_string = self._decrypt_with_common_cipher(json_ciphertext, common_key)
        return json.loads(json_string)

    @api.model
    def create_hash_from_data(self, datas, prefix='hash_'):
        hashkey = ''
        store_data = {
            '_store_date_': fields.Datetime.to_string(fields.Datetime.now()),
            'data': datas
        }
        encryption_key = self._get_encrypt_key() 
        common_key = self._get_common_key()
        encrypted_data = self._encrypt_json_with_common_cipher(store_data, common_key)
        hashkey = hmac.new(encrypted_data.encode('utf-8'), encryption_key.encode('utf-8'), sha256).hexdigest()
        res_model = datas.get('res_model')
        res_id = datas.get('res_id')
        # update old hashed
        if res_model and res_id:
            sql_str = f"""UPDATE security_hash_data SET is_latest=NULL WHERE res_model='{res_model}' AND res_id={res_id}"""
            self.env.cr.execute(sql_str)
        self.create({
            'encrypted_data': encrypted_data,
            'common_key': common_key,
            'hashkey': hashkey,
            'res_model': res_model,
            'res_id': res_id
        })
        result = f'{prefix}{hashkey}'
        return result

    @api.model
    def get_data_from_hash(self, hashkey, prefix='hash_', raise_if_error=True):
        encryption_key = self._get_encrypt_key()
        if prefix:
            hashkey = hashkey.replace(prefix, '')
        stored = self.search_read([('hashkey', '=', hashkey)], ['common_key', 'encrypted_data', 'is_latest'], order='create_date desc', limit=1)
        if not stored:
            msg = _('Data is missing or removed')
            if raise_if_error:
                raise Warning(msg)
            return {
                'code': 404,
                'msg': msg
            }
        # TODO: check/bypass
        # checked_hash = hmac.new(stored[0]['encrypted_data'].encode('utf-8'), encryption_key.encode('utf-8'), sha256).hexdigest()
        # data_is_valid = hmac.compare_digest(checked_hash, hashkey)
        # if not data_is_valid:
        #     msg = _('Invalid data found, stored data has been modified')
        #     if raise_if_error:
        #         raise Warning(msg)
        #     return {
        #         'code': 505,
        #         'msg': msg
        #     }
        return {
            'code': 200,
            'is_latest': stored[0]['is_latest'],
            'data': self._decrypt_json_with_common_cipher(stored[0]['encrypted_data'], stored[0]['common_key'])['data']
        }

    def get_json_data_from_hash(self, hashkey, prefix='hash_'):
        json_data = self.get_data_from_hash(hashkey, prefix=prefix, raise_if_error=False)
        if json_data['code'] == 200:
            return json_data['data']
        return {}

    @api.model
    def create_qrcode_from_data(self, datas, prefix='hash_'):
        hashkey = self.create_hash_from_data(datas, prefix=prefix)
        return self.create_qrcode_img_string(hashkey)

    @api.model
    def create_qrcode_img_string(self, msg):
        """ Print QR Code for the provided string """
        qr_code = qrcode.QRCode(version=7, box_size=16, border=1)
        qr_code.add_data(msg)
        qr_code.make(fit=True)
        qr_img = qr_code.make_image()
        buffer = BytesIO()
        qr_img.save(buffer, format="PNG")
        img_str = base64.b64encode(buffer.getvalue())
        return img_str
