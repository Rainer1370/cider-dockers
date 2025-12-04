define(['marionette',
        'models/fft',
        'views/fftview',
        'models/hist',
        'views/hist',
        'views/scopeview',
        'views/pbmca',
        'views/table',
        'collections/gains',
        'json!data/gains.json',
], function(Marionette, 
        FFT, FFTView, Hist, HistView, ScopeView, PBMCAView,
        TableView, Gains, GainsJSON) {
       

    var GainCell = Backgrid.Cell.extend({
        render: function() {
            var gval = 3
            if (this.model.get('generation') == 2) {
                var g = this.column.get('gains').findWhere({ gainid: this.model.get('gain') })
                if (g) gval = g.get('std')    
            }

            var pass = this.model.get('stddev') < gval 

            if (this.model.get('open') == '0') this.$el.html((pass ? 'Pass' : 'Fail')+' (<span class="'+(pass ? 'active' : 'inactive')+'">'+this.model.get('stddev').toFixed(2)+'</span>) ['+gval.toFixed(1)+']')
            else this.$el.text(this.model.get('stddev').toFixed(2))

            return this
        }
    })


    return Marionette.LayoutView.extend({
        template: _.template('<h3 class="title"><%-title%></h3><h3>Playback Tests</h3><div class="pb inline-plot"></div><div class="ptab"></div><br /><h3>Temperatures</h3><div class="ttab"></div><br /><h3>Signal Tests</h3><div class="scs inline-plot"></div><div class="shist inline-plot"></div><div class="stab"></div><br /><h3>Noise Tests</h3><div class="nhist inline-plot"></div><div class="fft inline-plot"></div><div class="wrap"></div>'),

        templateHelpers: function() {
            return  {
                title: this.model.get('name') + ' Test - ' + this.model.get('date')
            }
        },

        regions: {
            rhist: '.nhist',
            rfft: '.fft',
            rwrap: '.wrap',

            rstab: '.stab',
            rscope: '.scs',
            rshist: '.shist',

            rptab: '.ptab',
            rpb: '.pb',

            rttab: '.ttab',
        },


        initialize: function(options) {
            this.tdata = new Backbone.Collection()
            this.pdata = new Backbone.Collection()
            this.ndata = new Backbone.Collection()
            this.sdata = new Backbone.Collection()

            this.hists = new Backbone.Collection()
            this.ffts = new Backbone.Collection()

            this.shists = new Backbone.Collection()
            this.scopes = new Backbone.Collection()

            this.gains = new Gains()

            if (this.getOption('local')) this.gains.reset(GainsJSON)
            else this.gains.fetch()
                
            this.loadData()
        },


        loadData: function() {
            files = { 
                playback: this.pdataLoaded,
                noise: this.ndataLoaded, 
                signal: this.sdataLoaded,
                temperatures: this.tdataLoaded,
            }

            _.each(files, function(fn, f) {
                if (this.model.get('files').indexOf(f+'.json') > -1) {
                    Backbone.ajax({
                        dataType: 'json',
                        url: app.apiurl+'/test/'+this.model.get('name')+'/'+f,
                        success: fn.bind(this)
                    })
                } else if (this.model.has(f)) {
                    fn.call(this, this.model.get(f))
                }
            }, this)
        },

        pdataLoaded: function(resp) {
            this.pdata.reset(resp)
        },


        tdataLoaded: function(resp) {
            this.tdata.reset(resp)
        },


        ndataLoaded: function(resp) {
            this.ndata.reset(resp)

            if (this.ndata.length) {
                var chans = this.ndata.where({ gain: 0 })
                var ffts = []
                var hists = []
                _.each(chans, function(c) {
                    ffts.push(new FFT({ yf: c.get('fft').yf, xf: c.get('fft').xf, channel: c.get('chan'), open: c.get('open') }))
                    hists.push(new Hist({ data: c.get('hist'), channel: c.get('chan'), open: c.get('open') }))
                }, this)

                this.ffts.reset(ffts)
                this.hists.reset(hists)
            }

        },

        sdataLoaded: function(resp) {
            this.sdata.reset(resp)

            if (this.sdata.length) {
                var hists = []
                var scopes = []
                this.sdata.each(function(c) {
                    scopes.push(new Backbone.Model({ data: c.get('data'), channel: c.get('chan'), freq: c.get('freq') }))
                    hists.push(new Hist({ data: c.get('hist'), channel: c.get('chan'), freq: c.get('freq') }))
                }, this)

                this.scopes.reset(scopes)
                this.shists.reset(hists)
            }
        },


        onShow: function() {
            this.rttab.show(new TableView({
                pages: false,
                collection: this.tdata,
                columns: [
                    { name: 't1', label: 'Temperature 1', cell: 'string', editable: false },
                    { name: 't2', label: 'Temperature 2', cell: 'string', editable: false },
                    { name: 't3', label: 'Temperature 3', cell: 'string', editable: false },
                    { name: 't4', label: 'Temperature 4', cell: 'string', editable: false },
                ],
                backgrid: {
                  emptyText: 'No temperatures measured'
                }
            }))

            this.rptab.show(new TableView({
                pages: false,
                collection: this.pdata,
                columns: [
                    { name: 'chan', label: 'Channel', cell: 'string', editable: false },
                    { name: 'counts', label: 'Counts', cell: 'string', editable: false },
                    { name: 'dt', label: 'Deadtime (%)', cell: 'number', decimals: 2, editable: false },
                    { name: 'ticks', label: 'Ticks (12.5ns)', cell: 'string', editable: false },
                    { name: 'allevent', label: 'All Event', cell: 'string', editable: false },
                ],
                backgrid: {
                  emptyText: 'No playback tests measured'
                }
            }))


            this.rstab.show(new TableView({
                pages: false,
                collection: this.sdata,
                columns: [
                    { name: 'chan', label: 'Channel', cell: 'string', editable: false },
                    { name: 'freq', label: 'Frequency (kHz)', cell: 'string', editable: false },
                    { name: 'vpp', label: 'Vpp', cell: 'string', editable: false },
                    { name: 'voff', label: 'Voff', cell: 'string', editable: false },
                    { name: 'min', label: 'Min', cell: 'string', editable: false },
                    { name: 'max', label: 'Max', cell: 'string', editable: false },
                ],
                backgrid: {
                  emptyText: 'No signal tests measured'
                }
            }))


            this.rwrap.show(new TableView({
                pages: false,
                collection: this.ndata,
                columns: [
                    { name: 'chan', label: 'Channel', cell: 'string', editable: false },
                    { name: 'gain', label: 'Gain', cell: 'string', editable: false },
                    { name: 'open', label: 'Open', cell: 'string', editable: false },
                    { name: 'offset', label: 'Offset', cell: 'number', decimals: 0, editable: false },
                    { label: 'RMS Noise', cell: GainCell, editable: false, gains: this.gains },
                ],
                backgrid: {
                  emptyText: 'No noise tests measured'
                }
            }))

            if (this.model.get('files').indexOf('signal.json') > -1 || this.model.has('signal')) {
                this.rscope.show(new ScopeView({ collection: this.scopes }))
                this.rshist.show(new HistView({ collection: this.shists }))
            } else {
                this.$el.find('.scs').hide()
                this.$el.find('.shist').hide()
            }

            if (this.model.get('files').indexOf('noise.json') > -1 || this.model.has('noise')) {
                this.rhist.show(new HistView({ collection: this.hists }))
                this.rfft.show(new FFTView({ collection: this.ffts }))
            } else {
                this.$el.find('.fft').hide()
                this.$el.find('.nhist').hide()
            }

            if (this.model.get('files').indexOf('playback.json') > -1 || this.model.has('playback')) {
                this.rpb.show(new PBMCAView({ collection: this.pdata }))
            } else {
                this.$el.find('.pb').hide()
            }
        },


    })       
       
})