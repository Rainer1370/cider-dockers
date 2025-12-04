define(['marionette',
    'views/scopeconfig',
    'views/plot',
    'collections/streams',
], function(Marionette, ScopeConfigView, ScopePlotView, Streams) {
       

    return Marionette.LayoutView.extend({
        template: _.template('<h2><a href="#scope">Scope Mode</a></h2><section class="config"></section><section class="plot"></section>'),

        regions: {
            rplot: '.plot',
            rconfig: '.config',
        },

        checkRender: function() {
            console.log('scope network changed', this.serverview.network())
            if (this.serverview.network()) this.onShow()
        },

        initialize: function(options) {
            this.serverview = options.server

            this.listenTo(this.serverview, 'network', this.checkRender, this)

            this.streams = new Streams()
        },

        onShow: function() {
            console.log('scope onShow')
            this.plotview = new ScopePlotView({ streams: this.streams })
            this.rplot.show(this.plotview)

            this.scopeconfigview = new ScopeConfigView({ streams: this.streams, server: this.serverview })
            this.rconfig.show(this.scopeconfigview)
        },


    })

})