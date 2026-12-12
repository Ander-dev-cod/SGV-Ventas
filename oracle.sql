CREATE TABLE usuarios(id INTEGER PRIMARY KEY,nombre VARCHAR2(120) NOT NULL,usuario VARCHAR2(60) UNIQUE NOT NULL,clave VARCHAR2(200) NOT NULL,rol VARCHAR2(20) NOT NULL,activo INTEGER,creado VARCHAR2(19),acceso VARCHAR2(19));
CREATE TABLE clientes(id INTEGER PRIMARY KEY,nombre VARCHAR2(120) NOT NULL,documento VARCHAR2(40) UNIQUE NOT NULL,telefono VARCHAR2(40),email VARCHAR2(120),direccion VARCHAR2(180),creado VARCHAR2(19));
CREATE TABLE productos(id INTEGER PRIMARY KEY,codigo VARCHAR2(40) UNIQUE NOT NULL,nombre VARCHAR2(120) NOT NULL,descripcion VARCHAR2(200),categoria VARCHAR2(80),compra INTEGER NOT NULL,precio INTEGER NOT NULL,stock INTEGER DEFAULT 0 NOT NULL,minimo INTEGER,activo INTEGER,CHECK(precio>compra AND compra>=0 AND stock>=0 AND minimo>=0));
CREATE TABLE movimientos(id INTEGER PRIMARY KEY,producto INTEGER REFERENCES productos(id),usuario INTEGER REFERENCES usuarios(id),fecha VARCHAR2(19),motivo VARCHAR2(120),cantidad INTEGER);
CREATE TABLE cajas(id INTEGER PRIMARY KEY,usuario INTEGER REFERENCES usuarios(id),apertura VARCHAR2(19),inicial INTEGER,cierre VARCHAR2(19),contado INTEGER,esperado INTEGER);
CREATE UNIQUE INDEX turno ON cajas(CASE WHEN cierre IS NULL THEN usuario END);
CREATE TABLE ventas(id INTEGER PRIMARY KEY,caja INTEGER REFERENCES cajas(id),cliente INTEGER REFERENCES clientes(id),fecha VARCHAR2(19),subtotal INTEGER,impuesto INTEGER,total INTEGER,efectivo INTEGER,tarjeta INTEGER,transferencia INTEGER,estado VARCHAR2(15),CHECK(total=efectivo+tarjeta+transferencia));
CREATE TABLE detalles(id INTEGER PRIMARY KEY,venta INTEGER REFERENCES ventas(id),producto INTEGER REFERENCES productos(id),nombre VARCHAR2(120),cantidad INTEGER CHECK(cantidad>0),precio INTEGER,costo INTEGER);
CREATE TABLE auditoria(id INTEGER PRIMARY KEY,usuario INTEGER REFERENCES usuarios(id),fecha VARCHAR2(19),evento VARCHAR2(350));
CREATE SEQUENCE sgv_seq START WITH 100;
CREATE OR REPLACE PROCEDURE mover_stock(p_id NUMBER,p_usuario NUMBER,p_fecha VARCHAR2,p_motivo VARCHAR2,p_cantidad NUMBER) AS
BEGIN
 UPDATE productos SET stock=stock+p_cantidad WHERE id=p_id AND stock+p_cantidad>=0;
 IF SQL%ROWCOUNT=0 THEN raise_application_error(-20001,'Stock insuficiente'); END IF;
 INSERT INTO movimientos VALUES(sgv_seq.NEXTVAL,p_id,p_usuario,p_fecha,p_motivo,p_cantidad);
END;
/

