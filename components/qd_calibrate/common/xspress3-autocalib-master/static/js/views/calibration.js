define(['marionette',
  'views/moduleplot',
	'views/calibrationconfig',
  'models/module',
], function(Marionette, ModulePlotView, CalibrationConfig, Module) {
       

  	return Marionette.LayoutView.extend({
  		  template: _.template('<h2><a href="#calib">Calibration</a></h2><section class="config"></section><section class="plot"></section>'),

  		  regions: {
  			   rplot: '.plot',
  			    rconfig: '.config',
  		  },

  		  initialize: function(options) {
            this.server = options.server

            this.modules = new Backbone.Collection()

      			// this.module = new Module()
      			// this.module.queryParams.module = 'xsp3_sys0_chan0'
      			// this.module.doFetch()
    		},

  		  onShow: function() {
  			    // this.rplot.show(new ModulePlotView({ module: this.module }))
            // this.rconfig.show(new CalibrationConfig({ server: this.server, module: this.module }))
            this.rplot.show(new ModulePlotView({ modules: this.modules }))
            this.configview = new CalibrationConfig({ server: this.server, modules: this.modules })
            this.listenTo(this.configview, 'setting:update', this.settingUpdate)
            this.rconfig.show(this.configview)
  		  },

        settingUpdate: function(name, value) {
            this.trigger('setting:update', name, value)
        }

  	})

})