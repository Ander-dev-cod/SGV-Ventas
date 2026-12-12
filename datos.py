import os, sqlite3, hashlib, secrets, hmac, re
from datetime import datetime
from pathlib import Path
from contextlib import contextmanager
from threading import RLock

def ahora():
    return datetime.now().isoformat(' ',timespec='seconds')

def hash_pw(p,s=None):
    s=s or secrets.token_hex(16)
    return s+'$'+hashlib.pbkdf2_hmac('sha256',p.encode(),s.encode(),300000).hex()

def validar(ok,msg):
    if not ok: raise ValueError(msg)

class Datos:
    def __init__(self):
        self.lock=RLock()
        self.oracle=os.getenv('SGV_DSN')
        if self.oracle:
            import oracledb
            self.db=oracledb.connect(user=os.environ['SGV_USER'],password=os.environ['SGV_PASS'],dsn=self.oracle)
        else:
            self.db=sqlite3.connect('ventas.db',check_same_thread=False)
            self.db.execute('pragma foreign_keys=on')
            if not self.rows("select name from sqlite_master where name='usuarios'"):
                self.db.executescript(Path('esquema.sql').read_text(encoding='utf-8-sig'))
        self.uid=None
        self.rol=''
        if not self.rows('select id from usuarios'):
            with self.tx():
                for i,u,r in [(1,'admin','Administrador'),(2,'caja','Cajero')]:
                    self.add('usuarios',i,r,u,hash_pw(u+'123'),r,1,ahora(),None)
                self.add('clientes',1,'Consumidor Final','0','','','',ahora())
                for i,n,c,p,q in [(1,'Café molido 500 g',14000,18500,18),(2,'Leche entera 1 L',3200,4500,3),(3,'Arroz 1 kg',3600,5200,24),(4,'Chocolate 250 g',6000,8500,12)]:
                    self.add('productos',i,'P00'+str(i),n,'','Alimentos',c,p,0,4,1)
                    self.add('movimientos',i,i,1,ahora(),'Carga inicial',q)
                    self.run('update productos set stock=:1 where id=:2',q,i)

    def run(self,sql,*args):
        cur=self.db.cursor()
        cur.execute(sql,args)
        return cur

    def rows(self,sql,*args):
        with self.lock: return self.run(sql,*args).fetchall()

    def first(self,sql,*args):
        return next(iter(self.rows(sql,*args)),None)

    def key(self,t):
        return self.first('select sgv_seq.nextval from dual' if self.oracle else f'select coalesce(max(id),0)+1 from {t}')[0]

    def add(self,t,*v):
        args=','.join(':'+str(i+1) for i in range(len(v)))
        self.run(f'insert into {t} values ({args})',*v)

    @contextmanager
    def tx(self):
        with self.lock:
            try:
                if not self.oracle: self.run('begin immediate')
                yield
                self.db.commit()
            except Exception:
                self.db.rollback()
                raise

    def log(self,event):
        self.add('auditoria',self.key('auditoria'),self.uid,ahora(),event)

    def login(self,u,p):
        with self.tx():
            row=self.first('select id,rol,clave from usuarios where usuario=:1 and activo=1',u)
            validar(row and hmac.compare_digest(row[2],hash_pw(p,row[2].split('$')[0])),'Credenciales incorrectas o cuenta inactiva')
            self.uid,self.rol=row[:2]
            self.run('update usuarios set acceso=:1 where id=:2',ahora(),self.uid)
            self.log('Inicio de sesión')

    def permiso(self,*roles):
        validar(self.uid and self.rol in roles,'Acceso restringido')

    def save(self,t,k,v):
        self.permiso('Administrador',*(['Cajero'] if t=='clientes' else []))
        with self.tx():
            fields={'usuarios':'nombre usuario clave rol activo','clientes':'nombre documento telefono email direccion','productos':'codigo nombre descripcion categoria compra precio minimo activo'}[t].split()
            validar(v[0] and v[1],'Completa los primeros dos campos')
            if t=='usuarios':
                validar(k!=self.uid or (v[3]==self.rol and v[4]),'Conserva tu acceso de administrador')
                if k and not v[2]: v[2]=self.first('select clave from usuarios where id=:1',k)[0]
                else:
                    validar(len(v[2])>=6,'Mínimo 6 caracteres')
                    v[2]=hash_pw(v[2])
            if t=='productos':
                validar(v[5]>v[4]>=0 and v[6]>=0,'Venta debe superar compra. Usa valores no negativos')
            if t=='clientes': validar(k!=1,'El consumidor final está reservado')
            if k:
                sets=','.join(f'{f}=:{i+1}' for i,f in enumerate(fields))
                self.run(f'update {t} set {sets} where id=:{len(v)+1}',*v,k)
            else:
                k=self.key(t)
                if t=='productos': v.insert(6,0)
                else: v.append(ahora())
                if t=='usuarios': v.append(None)
                self.add(t,k,*v)
            self.log(f'Guardado en {t} #{k} · {v[0]}')

    def move(self,k,q,why):
        if self.oracle:
            self.db.cursor().callproc('mover_stock',[k,self.uid,ahora(),why,q])
        else:
            validar(self.run('update productos set stock=stock+:1 where id=:2 and stock+:3>=0',q,k,q).rowcount,'Stock insuficiente')
            self.add('movimientos',self.key('movimientos'),k,self.uid,ahora(),why,q)
        self.log(f'{why} · producto {k} · {q:+}')

    def adjust(self,k,q,why):
        self.permiso('Administrador')
        validar(q!=0,'Cantidad inválida')
        with self.tx(): self.move(k,q,why)

    def turno(self):
        return self.first('select id,inicial,apertura from cajas where usuario=:1 and cierre is null',self.uid)

    def totals(self,k):
        return [x or 0 for x in self.first("select sum(total),sum(efectivo),sum(tarjeta),sum(transferencia) from ventas where caja=:1 and estado='Pagada'",k)]

    def cash(self,m,k=None):
        self.permiso('Cajero','Administrador')
        validar(m>=0,'Monto inválido')
        with self.tx():
            if k:
                t=self.turno()
                validar(t and t[0]==k,'Caja cerrada')
                esperado=t[1]+self.totals(k)[1]
                self.run('update cajas set cierre=:1,contado=:2,esperado=:3 where id=:4',ahora(),m,esperado,k)
                self.log(f'Cierre #{k} · diferencia {m-esperado}')
            else:
                self.add('cajas',self.key('cajas'),self.uid,ahora(),m,None,None,None)
                self.log('Apertura de caja')

    def sell(self,cart,client,pay,iva):
        self.permiso('Cajero','Administrador')
        with self.tx():
            t=self.turno()
            validar(t and cart,'Abre caja y agrega productos')
            items=[]
            for k,q in sorted(cart.items()):
                p=self.first('select nombre,precio,compra,stock from productos where activo=1 and id=:1'+(' for update' if self.oracle else ''),k)
                validar(p and 0<q<=p[3],'Producto inactivo o stock insuficiente')
                items.append((k,p[0],q,p[1],p[2]))
            sub=sum(i[2]*i[3] for i in items)
            validar(0<=iva<=100,'Impuesto inválido')
            tax=round(sub*iva/100)
            validar(min(pay)>=0 and sum(pay)==sub+tax,'Los pagos deben sumar el total exacto')
            n=self.key('ventas')
            self.add('ventas',n,t[0],client,ahora(),sub,tax,sub+tax,*pay,'Pagada')
            for item in items:
                self.add('detalles',self.key('detalles'),n,*item)
                self.move(item[0],-item[2],f'Venta #{n}')
            self.log(f'Venta #{n}')
            return n

    def cancel(self,n):
        self.permiso('Administrador')
        with self.tx():
            validar(self.run("update ventas set estado='Anulada' where id=:1 and estado='Pagada'",n).rowcount,'Factura ya anulada')
            for k,q in self.rows('select producto,cantidad from detalles where venta=:1',n):
                self.move(k,q,f'Anulación #{n}')
            self.log(f'Anulación #{n}')

