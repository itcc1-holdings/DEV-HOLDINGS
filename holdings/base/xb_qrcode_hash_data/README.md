## Config 

```python
    parameter: security_encrypt_key
```

## Function

- model: `'security.hash.data'`

- create hash: `create_hash_from_data(<data>[, prefix='hash_'])`

```
    => <string_hash>
```

- get data from hash: `get_data_from_hash(<hashkey>[, prefix='hash_'])`

```
    => {
        "code": <code>,
        "is_latest": True/False,
        "data": <data>,
    }
```

- get json data from hash: `get_json_data_from_hash(<hashkey>[, prefix='hash_'])`


```
    => {
        ...<data>
    }
```

- qrcode hash form data: `create_qrcode_from_data(<data>, [, prefix='hash_'])`

```
    => QR Code image as base64 string
```

- qrcode hash form string: `create_qrcode_img_string(<string>)`


```
    => QR Code image as base64 string
```