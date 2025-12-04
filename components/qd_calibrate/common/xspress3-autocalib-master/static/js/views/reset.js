define(['marionette',
        'collections/streams',
        'collections/streamsetups',
        'collections/calibrationcommands',
        'views/modal',

        'utils',

        'tpl!templates/reset.html',

        'jquery',
        'jquery.flot',
        'jquery.flot.resize',
        'jquery.flot.selection',
        'jquery.flot.downsample',
        'jquery.flot.axislabels',
], function(Marionette, 
    Streams, StreamSetups, CalibrationCommands,
    ModalView, utils, 
    template,
    $) {
       

    return Marionette.ItemView.extend({
        template: template,
        className: 'content',

        events: {
            'plothover': 'cursor',
            'plotclick': 'plotClick',
            'plotselected': 'plotSelect',
            'dblclick canvas': 'reset',

            'click a.nextreset': 'nextReset',
            'click a.prevreset': 'prevReset',

            'click a.refresh': 'refresh',
            'change @ui.ch': 'updateChannel',
            'change @ui.card': 'updateCard',
            'change input[type=text]': 'updateValue',
            'click @ui.zoom': 'toggleZoom',
        },

        ui: {
            cur: '.cursor',
            rc: '.resetcount',
            ch: 'select[name=channel]',
            card: 'select[name=card]',
            zoom: 'a.zoom',
            rl: 'span.raw_length',
            vl: 'span.veto_length',
            mv: 'input[name=measure]',
            cv: 'input[name=click]',
            all: 'input[name=all]',

            rdc: 'span.rdc',
            rcc: 'span.rcc',
            rda: 'span.rda',
            rca: 'span.rca',
        },


        plotClick: function(e, pos, item) {
            if (this._zoom) return
            if (this.plotZooming) return

            var qual = this.ui.cv.filter(':checked').val()
            var qt = this.$el.find('input[value='+qual+']')
            var cl = qt.attr('class')
            var val = item.datapoint[1]

            console.log('plot click', qual, cl, val)

            var cmd = this.calibrationcommands.findWhere({ type: cl })
            if (cmd) {
                if (this.ui.all.is(':checked')) {
                    sel = cmd.get('selected')
                    _.each(_.range(cmd.get('count')), function(i) {
                        cmd.set('selected', i)
                        cmd.set(qual, parseInt(val))
                    }, this)
                    cmd.set('selected', sel)
                } else cmd.set(qual, parseInt(val))
                cmd.save()
                this.populateSettings()
            }
        },


        plotSelect: function(e, ranges) {
            this.plotZooming = true
            if (this._zoom) this.zoom(e, ranges)
            else this.measure(e, ranges)

            var self = this
            setTimeout(function() {
                self.plotZooming = false
            }, 200)
        },

        reset: function(e) {
            this.zoom(e, {
              xaxis: {
                from: null, to: null
              },
              yaxis: {
                from: null, to: null
              },
            })
        },

        zoom: function(e, ranges) {
            var opts = this.plot.getOptions()
            opts.xaxes[0].min = ranges.xaxis.from
            opts.xaxes[0].max = ranges.xaxis.to
            opts.yaxes[0].min = ranges.yaxis.from
            opts.yaxes[0].max = ranges.yaxis.to

            if (ranges.xaxis.from != null && ranges.xaxis.to != null) {
                var data = []
                _.each(this._data, function(d, i) {
                    var s = {}
                    for (k in d) s[k] = d[k]
                    s.data = d.data.slice(ranges.xaxis.from, ranges.xaxis.to)
                    data.push(s)
                })
            } else var data = this._data

            this.plot.setData(data)

            this.plot.setupGrid()
            this.plot.draw()
            this.plot.clearSelection()
        },        

        toggleZoom: function(e) {
            e.preventDefault()
            this._zoom = !this._zoom
            this._zoom ? this.ui.zoom.addClass('active') : this.ui.zoom.removeClass('active')

            var opts = this.plot.getOptions()
            console.log('plotopts', opts)
            opts.selection.mode = this._zoom ? 'xy' : 'x'
            this.plot.setupGrid()
            this.plot.draw()
        },

        updateValue: function(e) {
            var attr = $(e.target).attr('name')
            var cl = $(e.target).attr('class')
            var val = $(e.target).val()

            var cmd = this.calibrationcommands.findWhere({ type: cl })
            if (cmd) {
                if (this.ui.all.is(':checked')) {
                    sel = cmd.get('selected')
                    _.each(_.range(cmd.get('count')), function(i) {
                        cmd.set('selected', i)
                        cmd.set(attr, parseInt(val))
                    }, this)
                    cmd.set('selected', sel)
                } else cmd.set(attr, parseInt(val))

                cmd.save()
                this.populateSettings()
            }
        },

        updateChannel: function() {
            this.channel = parseInt(this.ui.ch.val())
            this.populateSettings()
            this.setupStreams()
        },

        updateCard: function() {
            this.card = parseInt(this.ui.card.val())
            this.populateSettings()
            this.draw()
        },

        refresh: function(e) {
            if (e) e.preventDefault()
            this.server.scope()
            this.$el.find('figure').addClass('loading').css('opacity', 0.7)
        },


        measure: function(e, ranges) {
            var length = ranges.xaxis.to - ranges.xaxis.from
            this.plot.clearSelection()
            console.log('length', length)

            var qual = this.ui.mv.filter(':checked').val()
            var qt = this.$el.find('input[value='+qual+']')
            var cl = qt.attr('class')

            console.log('plot measure', qual, cl, length)

            var rc = this.calibrationcommands.findWhere({ type: cl })
            if (rc) {
                var nl = (qual == 'stretch' ? (length-this.raw_reset_length) : length).toFixed(0)
                if (this.ui.all.is(':checked')) {
                    sel = rc.get('selected')
                    _.each(_.range(rc.get('count')), function(i) {
                        rc.set('selected', i)
                        rc.set(qual,nl)
                    }, this)
                    rc.set('selected', sel)
                } else rc.set(qual, nl)

                rc.save()
                this.populateSettings()
            }
        },


        setupAndRun: function() {
            var self = this
            if (app.generation.get('generation') == 2) {
                Backbone.ajax({
                    url: '/api/scope/setstreams',
                    data: {
                        streams: 4
                    },
                    success: function() {
                        app.generation.set('scope_streams', 4)
                        self.setupStreams()
                    },
                })

            } else {
                self.setupStreams()
            }
        },


        populateSettings: function() {
            var cmds = [
                { 
                    type: 'reset-detector', 
                    quals: ['diff-thres-value', 'data-delay-value', 'diff-value', 'hold-off-value'], 
                    ch_ui: this.ui.rdc,
                    av_ui: this.ui.rda
                },
                {
                    type: 'reset-correct',
                    quals: ['stretch', 'extend-value'], 
                    ch_ui: this.ui.rcc,
                    av_ui: this.ui.rca  ,
                }
            ]

            var cpc = this.channels / this.cards
            var channel = (this.card * cpc) + this.channel

            _.each(cmds, function(c) {
                var cmd = this.calibrationcommands.findWhere({ type: c.type })
                if (cmd) {
                    if (!cmd.get('raw')) {
                        cmd.add()
                        avail = ['-1']
                    } else {
                        found = null
                        avail = []
                        _.each(_.range(cmd.get('count')), function(i) {
                            cmd.set('selected', i)
                            var ch = parseInt(cmd.get('channel'))
                            if (ch == channel || ch == -1) found = i
                            avail.push(cmd.get('channel'))
                        }, this)
                        if (found != null) cmd.set('selected', found)    
                        else {
                            cmd.add()
                            cmd.set('channel', channel)
                            cmd.set('selected', cmd.get('count')-1)
                            avail.push(channel)
                        }
                    }
                    console.log('cmd', c.type, cmd)
                    _.each(c.quals, function(k) {
                        this.$el.find('input[name='+k+']').val(cmd.get(k))
                    }, this)

                    c.ch_ui.text(cmd.get('channel'))
                    c.av_ui.text(avail.join(','))
                }
            }, this)
        },

        setupStreams: function() {
            if (app.generation.get('generation') == 2) {
                this.streamsetups.reset([
                    { stream: 0, channel: this.channel, type: 'inp' },
                    { stream: 1, channel: this.channel, type: 'reset-det' },
                    { stream: 2, channel: this.channel, type: 'servo-out' },
                    { stream: 5, channel: this.channel, type: 'dig-3-bit' },
                ])
            } else {
                this.streamsetups.reset([
                    { stream: 0, channel: this.channel, type: 'digital' },
                    { stream: 1, channel: this.channel, type: 'inp' },
                    { stream: 2, channel: this.channel, type: 'servo-out' },
                    { stream: 3, channel: this.channel, type: 'servo-out' },
                    { stream: 4, channel: this.channel, type: 'reset-det' },
                ])
            }

            var p = []
            this.streamsetups.each(function(s) {
                p.push(s.save())
            })

            var self = this
            $.when.apply($, p).done(this.refresh.bind(this,null))
        },


        cursor: function(e, pos, item) {
            if (!item) return
            this.ui.cur.html('x: '+item.datapoint[0].toFixed(1) + ' y: '+item.datapoint[1].toFixed(1))
        },
                                      
        initialize: function(options) {
            this.channel = options && options.channel ? options.channel : 0
            this.channels = options && options.channels ? options.channels : 1

            this.card = 0
            this.cards = options && options.cards ? options.cards : 1

            this._zoom = true

            this.first = true
            this.server = options.server
            this.listenTo(this.server, 'scope:update', this.updateStreams, this)

            this.length = 600
            this.reset_thresh = -500

            this.streamsetups = new StreamSetups()

            this.watch = true
            this.streams = new Streams()

            this.listenTo(this.streams, 'sync', this.dataChanged)

            this.streams.queryParams.length = this.getLength.bind(this)
            this.streams.queryParams.start = this.getStart.bind(this)
            this.streams.queryParams.reset_thresh = this.getResetThresh.bind(this)

            this.streams.fetch()

            this.lastReset = null

            this.calibrationcommands = new CalibrationCommands()
            this.calibrationcommands.fetch().done(this.populateSettings.bind(this))
        },


        populateChannel: function() {
            var chs = ''
            var cpc = this.channels / this.cards
            _.each(_.range(cpc), function(c) {
                chs += '<option value="'+c+'"">'+(c+1)+'</option>'
            }, this)
            this.ui.ch.html(chs).val(this.channel)
        },

        populateCard: function() {
            var crds = ''
            _.each(_.range(this.cards), function(c) {
                crds += '<option value="'+c+'">'+(c+1)+'</option>'
            }, this)
            this.ui.card.html(crds).val(0)
        },


        updateStreams: function(e) {
            this.first = false
            this.$el.find('figure').removeClass('loading').css('opacity', 1)
            this.streams.fetch().done(this.nextReset.bind(this,null))

        },

        getResetThresh: function() {
            return this.reset_thresh
        },

        getLength: function() {
            return this.length
        },

        getStart: function() {
            return this.start
        },


        dataChanged: function(e) {
            console.log('data changed', this.watch)
            if (this.watch && !this.first) {
                this.draw()
            }
        },

        
        setHeight: function() {
            this.$el.find('figure').height(400).width(600)
        },

        onShow: function() {
            console.log('rendering')
            this.setHeight()
            this.setupAndRun()
            this.populateChannel()
            this.populateCard()
        },


        nextReset: function(e) {
            if (e) e.preventDefault()

            if (!this.resets.length) return

            var cur = this.resets.indexOf(this.lastReset)
            if (cur == -1) cur = 0
            var next = null
            if ((cur+1) > this.resets.length-1) next = 0
            else next = cur + 1

            this.lastReset = this.resets[next]
            this.fetchReset()
        },


        prevReset: function(e) {
            if (e) e.preventDefault()

            if (!this.resets.length) return

            var cur = this.resets.indexOf(this.lastReset)
            if (cur == -1) cur = 0
            var next = null
            if ((cur-1) < 0) next = this.resets.length-1
            else next = cur - 1

            this.lastReset = this.resets[next]
            this.fetchReset()
        },    

        fetchReset: function() {
            this.$el.find('figure').addClass('loading').css('opacity', 0.7)
            this.start = parseInt(this.lastReset-100)
            this.streams.fetch()
        }, 

        populateResets: function() {
            var resets = []
            this.streams.each(function(st,i) {
                if (st.get('label').indexOf('ADC') > -1) {
                    resets = st.get('resets')
                }
            })

            this.resets = resets
            this.ui.rc.html(this.resets.length)
        },

        draw: function() {
            this.$el.find('figure').removeClass('loading').css('opacity', 1)
            this.populateResets()

            console.log('plotting')
            var options = {
                grid: {
                    borderWidth: 0,
                    hoverable: true,
                    clickable: true,
                },
                xaxis: {
                    minTickSize: 1,
                    tickDecimals: 0,
                    tickLength: 0,
                },
                yaxis: {
                    tickLength: 0,
                },
                selection: { mode: 'xy' },
                lines: {
                  lineWidth: 1,
                },
                series: {
                    downsample: {
                        threshold: 2000
                    }
                },
                axisLabels: {
                    show: true
                },
                xaxes: [{
                    axisLabel: 't',
                }],
                yaxes: [{
                    axisLabel: 'Value',
                }, { show: false }],

                legend: {
                    backgroundOpacity: 1,
                    labelFormatter: function(label, series) {
                        if (series.legend == false) return null
                        else return label
                    }
                },
            }

            var d = []
            var dg = []
            var str = 0
            var dig = false

            var raw_reset_length = null
            var raw_start = null
            var cor_reset_length = null
            var cor_start = null

            var names = app.generation.get('generation') == 2
                            ? { 0: 'ADC Input', 1: 'Reset Grad', 2: 'Reset Veto' }
                            : { 1: 'ADC Input', 2: 'Reset Veto', 4: 'Reset Grad' }

            var streams = this.streams.where({ card: this.card })

            _.each(streams, function(st,i) {
                if (app.generation.get('generation') == 2) {
                    if (st.get('sid') > 3) return
                } else {
                    if (st.get('sid') > 4) return
                }
                
                if (st.get('type') == 4) {
                    dig = 5
                    dst = 3

                    _.each(_.range(Math.min(dig, streams.length-1)), function(sid) {
                        _.each(_.range(dst), function(did) {
                            var s = []
                            _.each(st.get('data'), function(v,i) {
                                var val = v & (1 << (sid*dst)+did)
                                s.push([i,( val ) ? (sid*dst)+did+0.5 : (sid*dst)+did])

                                if ((did == 0 && sid == 1 && app.generation.get('generation') == 2) || 
                                        (did == 0 && sid == 4 && app.generation.get('generation') != 2)) {
                                    if (val && !raw_start) {
                                        raw_start = i
                                    }
                                    if (!val && raw_start) {
                                        raw_reset_length = i - raw_start
                                        raw_start = null
                                    }
                                }

                                if ((did == 2 && sid == 2 && app.generation.get('generation') == 2) ||
                                        (did == 2 && sid == 1 && app.generation.get('generation') != 2)) {
                                    if (val && !cor_start) {
                                        cor_start = i
                                    }
                                    if (!val && cor_start) {
                                        cor_reset_length = i - cor_start
                                        cor_start = null
                                    }
                                }
                            }, this)
                            dg.push({ yaxis: 2, label: 'Stream: ' +(sid+1)+' Digital: '+did, data: s, legend: false, hoverable: false, shadowSize: 0 })

                        }, this)
                    }, this)

                } else {
                    var s = []
                    _.each(st.get('data'), function(v,i) {
                        s.push([i,v])
                    })

                    d.push({ label: 'Card: '+(st.get('card')+1)+' Channel: ' + (st.get('channel')+1) + ' - ' +names[i], data: s, legend: true, shadowSize: 0 })
                    str++
                }
            }, this)

            console.log('raw', raw_reset_length, 'cor', cor_reset_length)
            this.raw_reset_length = raw_reset_length
            this.cor_reset_length = cor_reset_length

            this.ui.rl.text(this.raw_reset_length)
            this.ui.vl.text(this.cor_reset_length)
            
            if (dig) {
                var scols = utils.getColors(streams.length-1)
                var cols = []

                console.log('scols', scols)

                _.each(_.range(Math.min(dig, streams.length-1)), function(i) {
                    _.each(_.range(dst), function(j) {
                        cols.push(utils.shadeColor(scols[i], 0.3+(j*0.1)))
                    }, this)
                }, this)

                _.each(_.range(streams.length-1), function(i) {
                    cols.push(scols[i])
                })

                options.colors = cols

            } else options.colors = utils.getColors(d.length)
            

            dg = dg.slice(3)
            options.colors = options.colors.slice(3)

            if (app.generation.get('generation') != 2) {
                dg = dg.slice(0,3).concat(dg.slice(6,9))
                options.colors = options.colors.slice(0,3).concat(options.colors.slice(6,9)).concat(options.colors.slice(12))

                d[2].lines = {show: false}
                d[2].legend = false
            }

            this._data = dg.concat(d)
            console.log('plot data', this._data, options.colors)

            this.plot = $.plot(this.$el.find('figure'), this._data, options)
        },
          
        onDestroy: function() {
            // this.model.stop()
            if (this.plot) this.plot.shutdown()
        }
        
    })       
       
})