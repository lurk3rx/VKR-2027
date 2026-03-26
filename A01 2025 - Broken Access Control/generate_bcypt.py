import bcrypt

password = 'admin1223'
hash = '$2a$10$z9TE.kp12HmUxQhA2WTGjOoFsTJvo3tpdGun7ai9yHwshYVHsP92i'

print(bcrypt.checkpw(password.encode('UTF-8'), hash.encode('UTF-8')))