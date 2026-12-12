import flet as ft
from datos import Datos, validar, ahora
from pathlib import Path
import webbrowser,html,sqlite3

green='#006750'
dark='#12332D'
paper='#F4F6F2'
def money(n): return '$'+format(n or 0,',').replace(',','.')
def title(t): return ft.Text(t,size=22,weight='bold',color=dark)
def field(label,value='',**kw):
    return ft.TextField(label=label,value=str(value or ''),border_radius=8,**kw)
def pick(label,options,value=None):
    return ft.Dropdown(label=label,value=str(value if value!=None else options[0][0]),
        options=[ft.dropdown.Option(str(k),str(v)) for k,v in options])
def card(*children,**kw):
    return ft.Container(ft.Column(list(children),spacing=14),bgcolor='white',padding=22,border_radius=12,**kw)

def main(page:ft.Page):
    d=Datos()
    page.title='SGV · Sistema de Gestión de Ventas'
    page.theme_mode=ft.ThemeMode.LIGHT
    page.theme=ft.Theme(color_scheme_seed=green)
    page.padding=0
    page.bgcolor=paper
    page.window.width=1120
    page.window.height=680
    cart={}
    customer=[1]
    def note(s):
        page.open(ft.SnackBar(ft.Text(str(s)),bgcolor=dark))
    def action(fn):
        def call(e):
            try: fn()
            except Exception as ex:
                msg=str(ex)
                if 'UNIQUE' in msg or 'ORA-00001' in msg: msg='Registro duplicado. Revisa el código, documento o usuario.'
                note(msg)
        return call
    def btn(t,fn,secondary=False):
        return ft.ElevatedButton(t,height=44,on_click=action(fn),bgcolor='#E1F2EA' if secondary else green,
            color=dark if secondary else 'white',style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=7)))
    def row(*items):return ft.Row(list(items),wrap=True,run_spacing=10)
    def grid(labels,rows,actions=None):
        if not rows:return ft.Text('No hay registros para mostrar.',color='#607570')
        cols=labels.split('|')
        if actions:
            # Keep actions in the normal layout, outside fixed-height table cells.
            def record(values):
                fields=[ft.Column([ft.Text(label,size=12,color=green),
                                   ft.Text(str(value if value is not None else '—'),weight='w500')],
                                  spacing=3,width=155 if label in ('Nombre','Producto','Cliente','Último acceso','Fecha') else 88)
                        for label,value in zip(cols,values)]
                buttons=ft.Row(actions(values),spacing=10,wrap=True,run_spacing=8)
                return ft.Container(ft.Column([ft.Row(fields,wrap=True,spacing=12,run_spacing=8),buttons],
                                              spacing=10),padding=14,bgcolor=paper,border_radius=9)
            return ft.Column([record(r) for r in rows],spacing=10)
        table=ft.DataTable(columns=[ft.DataColumn(ft.Text(v,weight='bold',color=dark)) for v in cols],
            heading_row_color='#DEF1E8',column_spacing=23,horizontal_margin=12,
            rows=[ft.DataRow(cells=[ft.DataCell(ft.Text(str(v if v!=None else '—'))) for v in r]) for r in rows])
        return ft.Row([table],scroll='auto')
    def login():
        d.uid=None
        d.rol=''
        cart.clear()
        customer[0]=1
        u=field('Usuario',autofocus=True)
        p=field('Contraseña',password=True,can_reveal_password=True)
        def enter():
            d.login(u.value.strip(),p.value)
            home()
        p.on_submit=action(enter)
        page.clean()
        page.add(ft.Container(ft.Row([
            ft.Container(ft.Column([ft.Text('SGV',size=52,weight='bold',color='#ACE4CF'),
                ft.Text('Sistema de Gestión\nde Ventas',size=28,color='white',weight='bold'),
                ft.Divider(color='#43766A'),ft.Text('Ventas   /   Inventario   /   Caja',color='white')],alignment='center'),
                bgcolor=dark,padding=40,expand=1),
            ft.Container(ft.Column([ft.Text('ACCESO',color=green),title('Inicio de sesión'),u,p,
                btn('Ingresar',enter)],alignment='center',spacing=20),padding=40,expand=1,bgcolor='white')
            ],spacing=0,height=460,width=900,vertical_alignment='stretch'),alignment=ft.alignment.center,expand=True,padding=30))
    def screen(name,*body):
        menu=[('Panel principal',home),('Clientes',lambda:catalog('clientes')),('Productos',lambda:catalog('productos')),
            ('Inventario',inventory),('Caja',cash),('Punto de venta',pos),('Facturas',invoices),
            ('Reportes',reports),('Usuarios',lambda:catalog('usuarios')),('Auditoría',audit)]
        allowed={'Administrador':[x[0] for x in menu],'Cajero':['Panel principal','Clientes','Caja','Punto de venta','Facturas'],
            'Supervisor':['Panel principal','Inventario','Facturas','Reportes']}[d.rol]
        nav=ft.Column([ft.Text(' SGV',size=30,color='white',weight='bold'),ft.Divider(color='#31564D')]+[
            ft.Container(ft.Text(t,color='white'),bgcolor='#2E5D51' if t==name else None,
                on_click=action(fn),padding=11,border_radius=6) for t,fn in menu if t in allowed]+[
            ft.Divider(color='#31564D'),ft.Text(d.rol,color='#ACE4CF'),btn('Cerrar sesión',login),ft.Container(height=24)],scroll='auto',spacing=5)
        page.clean()
        page.add(ft.Row([ft.Container(nav,width=196,bgcolor=dark,padding=16),
            ft.Container(ft.Column([ft.Text('SGV    /    '+('Oracle' if d.oracle else 'SQLite local'),color=green),
            title(name),*body,ft.Container(height=36)],scroll='auto',spacing=18),padding=25,expand=True)],expand=True,vertical_alignment='stretch'))
    def home():
        low=d.rows('select codigo,nombre,stock,minimo from productos where activo=1 and stock<=minimo')
        count,total=d.first("select count(*),sum(total) from ventas where estado='Pagada' and substr(fecha,1,10)=:1",ahora()[:10])
        buttons=[btn('Ir a caja',cash),btn('Nueva venta',pos)] if d.rol!='Supervisor' else [btn('Ver reportes',reports)]
        screen('Panel principal',row(*[card(ft.Text(k),title(str(v)),width=210) for k,v in [
            ('Ventas de hoy',money(total)),('Facturas pagadas hoy',count),('Stock bajo',len(low))]]),
            card(title('Productos por reponer'),grid('Código|Producto|Disponible|Mínimo',low)),row(*buttons))
    names={'usuarios':'Usuarios','productos':'Productos','clientes':'Clientes'}
    def catalog(t,q=''):
        search=field('Buscar por nombre, código, documento o usuario',q,width=410)
        def find():catalog(t,search.value)
        search.on_submit=action(find)
        columns,labels={'usuarios':('id,nombre,usuario,rol,activo,acceso','ID|Nombre|Usuario|Rol|Activo|Último acceso'),
            'productos':('id,codigo,nombre,precio,stock,activo','ID|Código|Producto|Precio|Stock|Activo'),
            'clientes':('id,nombre,documento,telefono','ID|Nombre|Documento|Teléfono')}[t]
        results=[r for r in d.rows(f'select {columns} from {t} order by id') if q.lower() in ' '.join(map(str,r)).lower()]
        def acts(r):
            a=[btn('Editar',lambda:edit(t,r[0]),True)] if t!='clientes' or r[0]!=1 else []
            if t=='clientes':a.append(btn('Historial',lambda:invoices(r[0]),True))
            return a
        screen(names[t],card(row(search,btn('Buscar',find),btn('Crear',lambda:edit(t))),grid(labels,results,acts)))
    def edit(t,k=None):
        labels={'usuarios':['Nombre','Usuario','Contraseña','Rol','Activo'],
            'productos':['Código','Nombre','Descripción','Categoría','Compra','Venta','Mínimo','Activo'],
            'clientes':['Nombre','Documento','Teléfono','Correo','Dirección']}[t]
        v=['']*len(labels)
        if k:
            v=list(d.first(f'select * from {t} where id=:1',k)[1:])
            if t=='productos':v.pop(6)
            if t=='usuarios':v[2]=''
        controls=[]
        for i,label in enumerate(labels):
            if label=='Activo':c=ft.Switch(label='Activo',value=bool(v[i]) if k else True)
            elif label=='Rol':c=pick(label,[(x,x) for x in ['Cajero','Administrador','Supervisor']],v[i] or 'Cajero')
            else:c=field(label,str(v[i]) if v[i]!=None else '',password=label=='Contraseña')
            controls.append(c)
        def save():
            vals=[int(c.value) if isinstance(c.value,bool) else c.value.strip() for c in controls]
            if t=='productos':vals[4:7]=map(int,vals[4:7])
            d.save(t,k,vals)
            catalog(t)
        hint={'usuarios':'Al editar, deja la contraseña vacía para conservarla.','productos':'Registra las existencias en Inventario. Desactiva el producto para retirarlo.','clientes':'El documento debe ser único.'}[t]
        screen(names[t],card(title('Editar' if k else 'Crear'),ft.Text(hint),*controls,row(btn('Guardar',save),btn('Volver',lambda:catalog(t),True))))
    def inventory():
        items=d.rows('select id,nombre,stock,minimo from productos where activo=1 order by nombre')
        def movement():
            prod=pick('Producto',items_as_options(items))
            reason=pick('Movimiento',[(x,x) for x in ['Compra','Devolución','Pérdida','Ajuste positivo','Ajuste negativo']])
            qty=field('Cantidad')
            def save():
                q=int(qty.value)
                validar(q>0,'Cantidad inválida')
                d.adjust(int(prod.value),q*(-1 if reason.value in ['Pérdida','Ajuste negativo'] else 1),reason.value)
                inventory()
            screen('Inventario',card(prod,reason,qty,row(btn('Registrar',save),btn('Volver',inventory,True))))
        screen('Inventario',card(*([btn('Registrar movimiento',movement)] if d.rol=='Administrador' and items else []),
            grid('ID|Producto|Stock|Mínimo',items)),card(title('Movimientos'),grid('Fecha|Producto|Motivo|Unidades',d.rows(
            'select m.fecha,p.nombre,m.motivo,m.cantidad from movimientos m join productos p on p.id=m.producto order by m.id desc'))))
    def items_as_options(items):return [(r[0],r[1]) for r in items]
    def cash():
        t=d.turno()
        m=field('Efectivo contado' if t else 'Monto inicial','0')
        def submit():
            d.cash(int(m.value),t[0] if t else None)
            cash()
        body=[]
        if t:
            v=d.totals(t[0])
            body=[ft.Text('Apertura · '+t[2]),grid('Inicial|Ventas|Efectivo|Tarjeta|Transferencia|Esperado',[list(map(money,[t[1],*v,t[1]+v[1]]))]),btn('Ir al punto de venta',pos)]
        screen('Caja',card(title('Cierre de caja' if t else 'Apertura de caja'),*body,m,btn('Cerrar caja' if t else 'Abrir caja',submit)),
            card(title('Mis cierres'),grid('Cierre|Esperado|Contado|Diferencia',d.rows('select cierre,esperado,contado,contado-esperado from cajas where usuario=:1 and cierre is not null order by id desc',d.uid))))
    def pos(query=''):
        if not d.turno():
            screen('Punto de venta',card(title('Abre una caja antes de vender'),btn('Abrir caja',cash)))
            return
        products=d.rows('select id,codigo,nombre,precio,stock from productos where activo=1')
        data={p[0]:p for p in products}
        client=pick('Cliente',d.rows('select id,nombre||\' · \'||documento from clientes order by id'),customer[0])
        search=field('Código o producto',query,width=300)
        def refresh():
            customer[0]=int(client.value)
            pos(search.value)
        search.on_submit=action(refresh)
        for k in list(cart):
            if k not in data:cart.pop(k)
        def subtotal():
            return sum(data[k][3]*q for k,q in cart.items())
        heading=title('Carrito · '+money(subtotal()))
        quantities={}
        def change(k,q):
            new=cart.get(k,0)+q
            validar(0<=new<=data[k][4],'Stock insuficiente')
            if not new:
                cart.pop(k,None)
                refresh()
                return
            cart[k]=new
            if k not in quantities:
                refresh()
                return
            count,amount=quantities[k]
            count.value=str(new)
            amount.value=money(new*data[k][3])
            heading.value='Carrito · '+money(subtotal())
            page.update()
        def cart_line(k):
            count=ft.Text(str(cart[k]),size=18,width=48,text_align='center')
            amount=title(money(cart[k]*data[k][3]))
            quantities[k]=(count,amount)
            controls=ft.Row([btn('−',lambda:change(k,-1),True),count,btn('+',lambda:change(k,1))],
                            tight=True,spacing=6)
            return ft.Container(ft.Column([ft.Text(data[k][2]+' · '+money(data[k][3])+' por unidad'),
                                          row(controls,amount)]),bgcolor=paper,padding=12,border_radius=8)
        lines=[cart_line(k) for k in cart] or [ft.Text('Agrega un producto para comenzar.')]
        def checkout():
            sub=subtotal()
            validar(cart,'Carrito vacío')
            customer[0]=int(client.value)
            iva=field('Impuesto (%)','0')
            amounts=[field(x,'0') for x in ['Efectivo','Tarjeta','Transferencia']]
            total=title('Total '+money(sub))
            def update(e):
                if iva.value.isdigit() and int(iva.value)<=100:
                    total.value='Total '+money(sub+round(sub*int(iva.value)/100))
                    total.update()
            iva.on_change=update
            def auto(i):
                for j,c in enumerate(amounts):c.value=str(sub+round(sub*int(iva.value)/100)) if i==j else '0'
                page.update()
            def pay():
                n=d.sell(cart,customer[0],[int(c.value or 0) for c in amounts],int(iva.value))
                cart.clear()
                customer[0]=1
                invoice(n)
            screen('Cobro',card(total,iva,ft.Text('Elige un medio o distribuye el pago mixto en los tres campos.'),
                row(*[btn(c.label,lambda i=i:auto(i),True) for i,c in enumerate(amounts)]),*amounts,
                row(btn('Confirmar venta',pay),btn('Volver',pos,True))))
        screen('Punto de venta',card(client,heading,*lines,
            btn('Cobrar',checkout)),card(row(search,btn('Buscar',refresh)),
            grid('ID|Código|Producto|Precio|Stock',[p for p in products if query.lower() in (p[1]+' '+p[2]).lower()],
            lambda r:[btn('Agregar',lambda:change(r[0],1))])))
    def invoices(client=None):
        sql='select v.id,v.fecha,c.nombre,v.total,v.estado from ventas v join clientes c on c.id=v.cliente'
        rows=d.rows(sql+(' where v.cliente=:1' if client else '')+' order by v.id desc',*([client] if client else []))
        screen('Historial de compras' if client else 'Facturas',card(grid('Número|Fecha|Cliente|Total|Estado',rows,
            lambda r:[btn('Detalle',lambda:invoice(r[0]))])))
    def invoice(n):
        date,name,doc,sub,tax,total,status=d.first('select v.fecha,c.nombre,c.documento,v.subtotal,v.impuesto,v.total,v.estado from ventas v join clientes c on c.id=v.cliente where v.id=:1',n)
        lines=d.rows('select nombre,cantidad,precio,cantidad*precio from detalles where venta=:1',n)
        head=f'Factura #{n} · {status}'
        info=f'{date}  |  {name}  |  Doc. {doc}'
        summary=f'Subtotal {money(sub)}   ·   Impuesto {money(tax)}   ·   Total {money(total)}'
        def print_bill():
            path=Path(f'Factura-{n}.html').resolve()
            table=''.join('<tr>'+''.join('<td>'+html.escape(str(x))+'</td>' for x in line)+'</tr>' for line in lines)
            path.write_text(f'<meta charset="utf-8"><style>body{{font:16px Arial;margin:8%}}td,th{{padding:12px;border-bottom:1px solid #ccc}}</style><h1>SGV · {head}</h1><p>{html.escape(info)}</p><table><tr><th>Producto<th>Cantidad<th>Precio<th>Subtotal</tr>{table}</table><h3>{summary}</h3><script>window.print()</script>',encoding='utf8')
            webbrowser.open(path.as_uri())
        def cancel():
            def yes():
                d.cancel(n)
                invoice(n)
            screen('Anular factura',card(title(head),ft.Text('Se reintegrarán las unidades al inventario.'),row(btn('Confirmar anulación',yes),btn('Volver',lambda:invoice(n),True))))
        buttons=[btn('Imprimir / PDF',print_bill),btn('Ver facturas',invoices,True)]
        if d.rol=='Administrador' and status=='Pagada':buttons.append(btn('Anular',cancel,True))
        if d.rol!='Supervisor':buttons.append(btn('Nueva venta',pos))
        screen('Facturas',card(title(head),ft.Text(info),grid('Producto|Cantidad|Precio|Subtotal',lines),title(summary),row(*buttons)))
    def reports():
        v=" from ventas v join clientes c on c.id=v.cliente join cajas x on x.id=v.caja join usuarios u on u.id=x.usuario where v.estado='Pagada' "
        det=" from detalles a join ventas v on v.id=a.venta where v.estado='Pagada' group by a.producto,a.nombre "
        groups=[]
        for label,col in [('Día','substr(v.fecha,1,10)'),('Mes','substr(v.fecha,1,7)'),('Cliente','c.documento||\' · \'||c.nombre'),('Cajero','u.usuario')]:
            groups.append(card(title('Ventas e ingresos por '+label.lower()),grid(label+'|Ventas|Ingresos',d.rows(f'select {col},count(*),sum(v.total)'+v+'group by '+col+' order by 1 desc'))))
        groups.append(card(title('Más vendidos y ganancia bruta'),grid('Producto|Unidades|Ventas sin impuestos|Ganancia',d.rows('select a.nombre,sum(a.cantidad),sum(a.cantidad*a.precio),sum(a.cantidad*(a.precio-a.costo))'+det+'order by 2 desc'))))
        for name,cond in [('Inventario actual',''),('Stock bajo',' and stock<=minimo')]:
            groups.append(card(title(name),grid('Producto|Stock|Mínimo',d.rows('select nombre,stock,minimo from productos where activo=1'+cond))))
        screen('Reportes',*groups)
    def audit():
        def backup():
            filename='respaldo-'+ahora().replace(':','-')+'.db'
            con=sqlite3.connect(filename)
            with d.lock:d.db.backup(con)
            con.close()
            note('Copia guardada en '+filename)
        screen('Auditoría',card(*([] if d.oracle else [btn('Respaldar base local',backup)]),
            grid('Fecha|Usuario|Evento',d.rows('select a.fecha,u.usuario,a.evento from auditoria a join usuarios u on u.id=a.usuario order by a.id desc'))))
    login()

if __name__=='__main__':
    ft.app(target=main)

