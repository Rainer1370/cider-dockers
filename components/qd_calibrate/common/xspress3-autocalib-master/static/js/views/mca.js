define(['marionette', 'utils',
    'collections/mcas',
    'collections/savedmcas',
    'views/table',
    'tpl!templates/mca.html',
    'plotly'
], function(Marionette, utils,
    MCAs, SavedMCAs,
    TableView, template, Plotly) {


    var OptView = Marionette.ItemView.extend({
        template: _.template('Res: <%=fwhm.toFixed(1)%> Cen: <%=centre.toFixed(0)%> <input type="checkbox"> <%=channel%>'),

        events: {
            'change input[type=checkbox]': 'updateState',
        },

        ui: {
            sel: 'input[type=checkbox]',
        },

        updateState: function() {
            this.model.set('isSelected', this.ui.sel.is(':checked'))
        }
    })

    var OptsView = Marionette.CollectionView.extend({
        childView: OptView
    })


    var ChannelsCell = Backgrid.Cell.extend({
        render: function() {

            var optsview = new OptsView({ collection: this.model.get('mcas_col') })
            this.$el.append(optsview.render().$el)

            return this
        }
    })

    var DTCell = Backgrid.Cell.extend({
        render: function() {
            console.log('dtcell',this.model)
            var dt = this.model.get('timestampiso')
            if (dt instanceof Date) {
                var time = datetext = dt.toTimeString();
                time = datetext.split(' ')[0];
                var title = dt.getDate()+'/'+((dt.getMonth()+1)<10?'0'+(dt.getMonth()+1):dt.getMonth()+1)+'/'+dt.getFullYear()+' '+time

                this.$el.html(title)
            }

            return this
        }
    })


    var ICRCell = Backgrid.Cell.extend({
        render: function() {
            this.$el.text((parseFloat(this.model.get('kcounts'))/((100-parseFloat(this.model.get('dt')))*0.01)).toFixed(3))
            return this
        }
    })

    return Marionette.LayoutView.extend({
        template: template,

        events: {
            'click @ui.csw': 'csw',
            'click a.stop': 'stop',
            'click @ui.res': 'measureRes',
            'click a.save': 'refreshSaved',
            'click @ui.sel': 'selectRange',
            'click @ui.sca': 'scaleMCA',
            'change @ui.log': 'draw',
            'change @ui.cswt': 'checkCswt',
        },

        ui: {
            cswt: 'input[name=cswt]',
            csw: 'a.test',
            cts: '.counts',
            res: 'a.res',
            pk: 'input[name=peak]',
            rng: 'span.range',
            sca: 'a.sca',
            sel: 'a.sel',
            log: 'input[name=log]',
            rep: 'input[name=repeat]'
        },

        regions: {
            chs: 'div.res',
            saved: 'div.saved',
        },

        checkCswt: function(e) {
            try {
                val = parseFloat(this.ui.cswt.val())

                if (val > 55) {
                    this.ui.cswt.addClass('ferror')
                    app.status({ message: 'Maximum exposure time is 55s' })
                    var self = this
                    setTimeout(function() {
                        self.ui.cswt.val(55).removeClass('ferror')
                    }, 1000)
                }
            } catch(err) {}
        },

        selectRange: function(e) {
            e.preventDefault()
            if (this.ui.sel.hasClass('active')) this.ui.sel.removeClass('active')
            else this.ui.sel.addClass('active')
        },

        scaleMCA: function(e) {
            e.preventDefault()

            this.ui.sca.find('i').addClass('fa-spin')
            var el = $('select[name=element]').val()
            this.server.runScript({ script: 'measure_gain', args: [el, this.bpkv, this.ui.pk.val(), this.bstart.val(), this.bstop.val()] })
        },

        updateGain: function(e) {
            this.ui.sca.find('i').removeClass('fa-spin')
            this.csw()
        },

        refreshSaved: function() {
            setTimeout(this.savedmcas.fetch.bind(this.savedmcas), 1000)
        },

        updateSaved: function() {
            this.savedmcas.fetch()
        },

        csw: function(e) {
            if (e) e.preventDefault()
            // this.disable(e.target)
            this.server.runScript({ script: 'csw_nb', args: [this.ui.cswt.val()] })
            this.ui.csw.find('i').addClass('fa-spin')
        },

        stop: function(e) {
            if (e) e.preventDefault()
            this.server.runScript({ script: 'stop' })
            this.ui.csw.find('i').removeClass('fa-spin')
            this.ui.rep.prop('checked', false)
        },

        measureRes: function (e) {
            if (e) e.preventDefault()
            this.ui.res.find('i').addClass('fa-spin')
            var el = $('select[name=element]').val()
            this.server.runScript({ script: 'measure_res', args: [el, this.ui.pk.val()] })
        },

        updateMCA: function(e) {
            this.ui.csw.find('i').removeClass('fa-spin')
            this.mcas.fetch()
            this.measureRes()
        },

        updateResTable: function(l) {
            var reg = /status: Channel: (.*) Centre: (.*) FWHM: (.*)/
            var mat = reg.exec(l)
            if (mat) {
                var m = this.mcas.findWhere({ channel: parseInt(mat[1]) })
                if (m) {
                  m.set('centre', (mat[2]*10*(100/this.bpkv)).toFixed(1))
                  m.set('fwhm', (mat[3]*1000).toFixed(1))
                }
            }
            this.ui.res.find('i').removeClass('fa-spin')

            if (this.ui.rep.is(':checked')) this.csw()
        },

        initialize: function(options) {
            this.bpkv = 100
            this.server = options.server

            this.listenTo(app,'advance:mode', this.setHeight, this)

            this.mcas = new MCAs()
            this.listenTo(this.mcas, 'sync', this.draw)
            this.mcas.fetch()

            this.listenTo(app, 'csw:update', this.draw)
            this.server.registerServerEvent({ regexp: /Acquisition Finished/, event: 'acq:finished' })
            this.server.registerServerEvent({ regexp: /Centre/, event: 'resol:finished' })
            this.listenTo(this.server, 'acq:finished', this.updateMCA, this)
            this.listenTo(this.server, 'resol:finished', this.updateResTable, this)
            this.listenTo(this.server, 'gain:finished', this.updateGain, this)

            if (options && options.calibconfig) {
                this.listenTo(options.calibconfig, 'setting:update', this.updateBinPerKeV)
            }

            this.listenTo(app, 'advance:mode', this.resize)

            this.savedmcas = new SavedMCAs()
            this.listenTo(this.savedmcas, 'mcas:changed', this.draw)
            this.savedmcas.fetch()
        },

        resize: function() {
            this.setHeight()
            Plotly.Plots.resize(this.$el.find('figure')[0])
        },

        updateBinPerKeV: function(name, value) {
            if (name == 'bpkv') {
                console.log('MCA got updated setting from calibconfig', name, value)
                if (value) this.bpkv = value
                this.draw()
            }
        },

        setHeight: function() {
            this.$el.find('figure').height(this.$el.find('section').height()-20)
        },

        onShow: function() {
            console.log('mca rend')
            this.setHeight()
            this.draw()

            this.chs.show(new TableView({
                pages: false,
                collection: this.mcas,
                columns: [
                    { name: 'channel', label: 'Channel', cell: 'string', editable: false },
                    { name: 'kcounts', label: 'Counts (k)', cell: 'string', editable: false },
                    { name: 'centre', label: 'Centre (eV)', cell: 'string', editable: false },
                    { name: 'fwhm', label: 'FWHM (ev)', cell: 'string', editable: false },
                    { name: 'dt', label: 'DT (%)', cell: 'number', decimals: 2, editable: false },
                    { label: 'ICR (k)', cell: ICRCell, editable: false },
                ],
                backgrid: {
                  emptyText: 'No resolution measured'
                }
            }))

            this.saved.show(new TableView({
                pages: false,
                collection: this.savedmcas,
                columns: [
                    { label: 'Date', cell: DTCell, editable: false },
                    { name: 'element', label: 'El', cell: 'string', editable: false },
                    { name: 'rate', label: 'Rate (kcps)', cell: 'string', editable: false },
                    { name: 'exposure', label: 'Exp (s)', cell: 'string', editable: false },
                    { label: 'Channels', cell: ChannelsCell, editable: false },
                ],
                backgrid: {
                  emptyText: 'No MCAs saved'
                }
            }))

            this.bstart = $('input[name=bstart]')
            this.bstop = $('input[name=bstop]')
        },

        draw: function() {
            console.log('plot mca')

            sc = 0
            this.savedmcas.each(function(m) {
                var sel = m.get('mcas_col').where({ isSelected: true })
                sc += sel.length
            })
            var scols = utils.getColors(this.mcas.length+sc)
            var d = []

            console.log('bpkv', (100/this.bpkv))
            var bpkv = this.bpkv
            this.mcas.each(function(m,i) {
                d.push({ 
                    name: 'Channel '+m.get('channel'), 
                    y: m.get('data'),
                    x: _.map(_.range(m.get('data').length), function(v) { return v*10*(100/bpkv) }),
                    type: 'scatter',
                    line: { color: scols[i], width: 1 }
                })
            })

            var sc = 0
            this.savedmcas.each(function(m) {
                var sel = m.get('mcas_col').where({ isSelected: true })
                _.each(sel, function(s) {
                    sc++
                    console.log('selected mca', s)
                    var dt = m.get('timestampiso')
                    var time = datetext = dt.toTimeString();
                    time = datetext.split(' ')[0];
                    var title = dt.getDate()+'/'+((dt.getMonth()+1)<10?'0'+(dt.getMonth()+1):dt.getMonth()+1)+'/'+dt.getFullYear()+' '+time

                    d.push({ 
                        name: title+' Ch '+s.get('channel'), 
                        y: s.get('data'),
                        x: _.map(_.range(s.get('data').length), function(v) { return v*10*(100/bpkv) }),
                        type: 'scatter',
                        line: { color: scols[this.mcas.length+sc], width: 1 }
                    })
                }, this)
            }, this)

            this._data = d
            var layout = {
                hovermode: 'closest',
                paper_bgcolor: 'rgba(0,0,0,0)',
                plot_bgcolor: 'rgba(0,0,0,0)',
                showlegend: true,
                legend: {
                    x: 0.88,
                    y: 1,
                    font: {
                        size: 10,
                    }
                },
                xaxis: {
                    title: 'Energy (eV)',
                    titlefont: {
                        size: 12
                    },
                    gridcolor: '#ccc',
                    zeroline: false,
                    tickfont: {
                      size: 10,
                      color: '#444'
                    },
                },
                yaxis: {
                    title: 'Counts',
                    titlefont: {
                        size: 12
                    },
                    gridcolor: '#ccc',
                    autorange: true,
                    zeroline: false,
                    tickfont: {
                      size: 10,
                      color: '#444'
                    },
                },
                margin: { 
                  t: 10, l: 40, b: 30, r: 10
                },
            }

            if (this.ui.log.is(':checked')) layout.yaxis.type = 'log'

            this.plot = Plotly.newPlot(this.$el.find('figure')[0], this._data, layout, {displayModeBar: false});
            this.listenTo(this.$el.find('figure')[0], 'plotly_relayout', this.select.bind(this))
        },

        xAxisFormatter: function(val, axis) {
            return val * 10
        },


        select: function(data) {
            console.log('zoom', data)
            if ('xaxis.range[0]' in data) {
                if (this.ui.sel.hasClass('active')) {
                    this.bstart.val(parseInt(data['xaxis.range[0]']/(1000/this.bpkv)))
                    this.bstop.val(parseInt(data['xaxis.range[1]']/(1000/this.bpkv)))

                    this.ui.sel.removeClass('active')
                }
            }
        },

    })

})